"""Optional small CPU language model. Never grants the generator access to tools."""
import os,threading
MODEL=os.getenv('LOCAL_CHAT_MODEL','Qwen/Qwen2.5-0.5B-Instruct')
mutex=threading.Lock()
model=tokenizer=None
def load():
    global model,tokenizer
    if model is None:
        import torch
        from transformers import AutoTokenizer,AutoModelForCausalLM
        torch.set_num_threads(3)
        tokenizer=AutoTokenizer.from_pretrained(MODEL,trust_remote_code=False)
        model=AutoModelForCausalLM.from_pretrained(MODEL,use_safetensors=True,trust_remote_code=False,dtype=torch.float32).eval()
def complete(message,brief,previous=''):
    import torch
    with mutex,torch.inference_mode():
        load()
        messages=[{'role':'system','content':'You are Kaelix. Give a concise, practical answer in plain English. No stunts, extreme sounds, risky or harmful activities. For audio demos use silent captions and visual storytelling. Avoid statistics, financial claims and numbers. Never claim to have taken an action. Campaign context: '+brief[:160]}]

        messages.append({'role':'user','content':message[:550]})
        ids=tokenizer.apply_chat_template(messages,add_generation_prompt=True,return_tensors='pt')
        out=model.generate(input_ids=ids,attention_mask=torch.ones_like(ids),max_new_tokens=112,do_sample=False,repetition_penalty=1.12,pad_token_id=tokenizer.eos_token_id)
        return tokenizer.decode(out[0,ids.shape[1]:],skip_special_tokens=True).strip(),ids.shape[1],out.shape[1]-ids.shape[1]
if __name__=='__main__':
    print(complete('Write a short tagline for a gaming headset.','Budget gaming headset'))
