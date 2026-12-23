import os, re, json
_LOCAL_CACHE = {}

def settings():
    name=os.getenv('LLM_PROVIDER','openai').lower()
    if name not in ('openai','gemini','local'):raise ValueError('LLM_PROVIDER must be openai, gemini, or local')
    if name=='local':
        return name,os.getenv('LOCAL_MODEL','Qwen/Qwen2.5-0.5B-Instruct'),'local'
    return name,os.getenv(name.upper()+'_MODEL','gpt-4o-mini' if name=='openai' else 'gemini-2.5-flash'),os.getenv(name.upper()+'_API_KEY')

def _load_local(model_name):
    if model_name not in _LOCAL_CACHE:
        import torch
        from transformers import AutoTokenizer, AutoModelForCausalLM
        torch.set_num_threads(min(8, os.cpu_count() or 4))
        tok = AutoTokenizer.from_pretrained(model_name, trust_remote_code=False)
        mod = AutoModelForCausalLM.from_pretrained(model_name, use_safetensors=True, trust_remote_code=False, dtype=torch.float32).eval()
        _LOCAL_CACHE[model_name] = (tok, mod)
    return _LOCAL_CACHE[model_name]

def connect(name,key,seconds=14):
    if name=='local':
        return {'provider':'local'}
    if name=='gemini':
        from google import genai
        return genai.Client(api_key=key,http_options={'timeout':seconds*1000,'retry_options':{'attempts':1}})
    from openai import OpenAI
    return OpenAI(api_key=key,timeout=seconds,max_retries=0)

def baseline(client,name,model,system,user):
    if name=='local':
        import torch
        tok, mod = _load_local(model)
        messages = [{'role':'system','content':system},{'role':'user','content':user}]
        ids = tok.apply_chat_template(messages, add_generation_prompt=True, return_tensors='pt')
        with torch.inference_mode():
            out = mod.generate(input_ids=ids, attention_mask=torch.ones_like(ids), max_new_tokens=96, do_sample=False, pad_token_id=tok.eos_token_id)
        text = tok.decode(out[0, ids.shape[1]:], skip_special_tokens=True).strip()
        m = re.search(r'\{[^{}]*\}', text, re.S)
        return m.group(0) if m else text
    if name=='gemini':
        return client.models.generate_content(model=model,contents=user,config={'temperature':0,'system_instruction':system,'response_mime_type':'application/json','max_output_tokens':400,'thinking_config':{'thinking_budget':0}}).text
    return client.chat.completions.create(model=model,messages=[dict(role='system',content=system),dict(role='user',content=user)],temperature=0,response_format={'type':'json_object'}).choices[0].message.content
