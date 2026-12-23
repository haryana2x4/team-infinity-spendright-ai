import os,time,math
RATES={'gpt-4o-mini':(.15,.60,.075),'gemini-2.5-flash':(.30,2.50,.03),'Qwen/Qwen2.5-0.5B-Instruct':(0.,0.,0.),'HuggingFaceTB/SmolLM2-360M-Instruct':(0.,0.,0.),'solver':(0.,0.,0.)}
def rates(model):
    if model=='solver':return RATES[model]
    if model not in RATES and not all(os.getenv(k) for k in ['INPUT_USD_M','OUTPUT_USD_M','CACHED_USD_M']):raise ValueError('Set custom model rates')
    r=tuple(float(os.getenv(k,v)) for k,v in zip(['INPUT_USD_M','OUTPUT_USD_M','CACHED_USD_M'],RATES.get(model,(0,0,0))))
    if not all(math.isfinite(v) and v>=0 for v in r):raise ValueError('Invalid rate')
    return r
def metrics(model,start,inp=0,out=0,cached=0):
    i,o,c=rates(model)
    cost=((inp-cached)*i+out*o+cached*c)/1e6
    return dict(llm_model=model,input_tokens=inp,output_tokens=out,cached_tokens=cached,cost_usd=cost,cost_inr=cost*float(os.getenv('USD_INR','86.0')),latency_ms=round((time.perf_counter()-start)*1000,2))
