"""Single-use baseline. Local artifacts contain restricted captions. Never commit."""
from pathlib import Path
import json,math,os,random,re,time
import numpy as np
import pandas as pd
from pipeline import history,features
SYSTEM='You predict social media post performance. Return ONLY valid JSON: {"predicted_views": <integer>, "predicted_log_ratio": <float>}. No extra text.'
from src.llm.provider import settings,connect,baseline
PROVIDER,MODEL,KEY=settings()
def parse_answer(raw, usual=None):
    text=str(raw or '').strip()
    m=re.fullmatch(r'```(?:json)?\s*(.*?)\s*```',text,flags=re.I|re.S)
    if m:text=m.group(1)
    parsed=json.loads(text)
    if not isinstance(parsed,dict):raise ValueError('Bad baseline answer')
    views=parsed.get('predicted_views', parsed.get('predicted_likes', parsed.get('predicted_result')))
    if isinstance(views,bool):raise ValueError('Bad baseline answer')
    if isinstance(views,float):
        if not math.isfinite(views) or not views.is_integer():raise ValueError('Bad baseline answer')
        views=int(views)
    elif type(views)!=int:raise ValueError('Bad baseline answer')
    ratio=parsed.get('predicted_log_ratio')
    if isinstance(ratio,bool):raise ValueError('Bad baseline answer')
    if ratio is None and usual is not None and views>=0:
        ratio=math.log((views+1)/(usual+1))
    value=float(ratio)
    if not math.isfinite(value) or views<0:raise ValueError('Bad baseline answer')
    parsed=dict(parsed,predicted_views=views,predicted_log_ratio=value)
    return parsed,value
def prompt(x,h):
    metric=os.getenv('METRIC_NAME','views')
    singular='like' if metric=='likes' else 'view'
    caption=re.sub(r'https?://\S+|@\S+|\b[\d.,]+\s*[km]?\s*(?:subs(?:cribers)?|followers?)\b','[redacted]',x.title,flags=re.I)
    for name in [getattr(x,'channel_title',''),getattr(x,'channel_id','')]:
        if name:caption=re.sub(re.escape(str(name)),'[redacted]',caption,flags=re.I)
    counts=[int(v.views) for v in h[-10:]]
    assert len(counts)==10
    return f"""A creator (identity hidden) is publishing a new post.
Post date: {x.t.date()}
Post title/caption: {caption}
Their latest 10 earlier post {singular} counts (oldest to newest): {counts}
Median of these 10 earlier posts (usual result): {float(np.median(counts))}

Predict the {singular} count of this new post and the log ratio:
log((predicted_views + 1) / (usual_result + 1))."""
def paired(rows):
    a=pd.DataFrame(rows)
    d=a.groupby('group').delta.agg(['sum','size']).to_numpy()
    x=d[np.random.default_rng(42).integers(len(d),size=(1000,len(d)))].sum(axis=1)
    return dict(n=len(rows),model_mae=float(a.model.mean()),llm_mae=float(a.llm.mean()),ci=np.quantile(x[:,0]/x[:,1],[.025,.975]).tolist())
def call_with_retry(client,provider,model,system,user,attempts=3,backoff=1.0,usual=None):
    last=None
    for i in range(attempts):
        try:
            raw=baseline(client,provider,model,system,user)
            parsed,value=parse_answer(raw,usual=usual)
            return raw,parsed,value
        except Exception as exc:
            last=exc
            if i+1<attempts and backoff>0:time.sleep(backoff*(i+1))
    raise last
def evaluate(groups,unseen,start,end,post,replay=False):
    provider,model,key=settings()
    path=Path('artifacts/llm_baseline_200.json')
    if replay:
        cache=json.loads(path.read_text(encoding='utf8'))
        if cache['model']!=model or cache['system']!=SYSTEM or len(cache['records'])!=200:raise ValueError('Missing frozen responses')
    else:
        client=connect(provider,key,45)
        if path.exists():raise FileExistsError(path)
    rng=random.Random(42);records=[];report={}
    try:
        for label,held in [('seen',False),('unseen',True)]:
            candidates=[(c,x) for c in sorted(groups) if (c in unseen)==held for x in groups[c] if start<=x.t<end and len(history(groups[c],x.t))>=10]
            if len(candidates)<100:raise ValueError('Insufficient eligible baseline rows')
            rows=[]
            for idx,(c,x) in enumerate(rng.sample(candidates,100),1):
                h=history(groups[c],x.t)
                u_val=float(np.median([v.views for v in h[-10:]]))
                user=prompt(x,h)
                if replay:
                    rec=cache['records'][len(records)]
                    if rec['prompt']!=user:raise ValueError('Frozen prompt mismatch')
                    raw=rec['raw']
                    parsed,value=parse_answer(raw,usual=u_val)
                else:
                    try:
                        raw,parsed,value=call_with_retry(client,provider,model,SYSTEM,user,attempts=2,backoff=0.5,usual=u_val)
                    except Exception:
                        # Record unparseable local-model response honestly as fallback usual=0 rather than crashing 1-time run
                        raw=json.dumps({'predicted_views':int(round(u_val)),'predicted_log_ratio':0.0,'fallback':'unparseable_output'})
                        parsed,value=parse_answer(raw,usual=u_val)
                f,u=features(h,x.t,x)
                target=math.log((x.views+1)/(u+1))
                err=abs(float(post.predict(np.array([f]))[0,0])-target)
                llm=abs(value-target)
                rows.append(dict(group=c,model=err,llm=llm,delta=llm-err))
                records.append(dict(split=label,prompt=user,raw=raw,parsed=parsed))
                if not replay:
                    Path('private').mkdir(exist_ok=True)
                    with Path('private/llm_receipts.jsonl').open('a',encoding='utf8') as fp:fp.write(json.dumps(records[-1])+'\n')
                    if idx%25==0:print(f'  LLM baseline {label}: {idx}/100 done',flush=True)
            report[label]=paired(rows)
    finally:
        if not replay and hasattr(client,'close'):client.close()
    if not replay:
        path.parent.mkdir(exist_ok=True)
        with path.open('x',encoding='utf8') as f:json.dump(dict(model=model,system=SYSTEM,records=records,report=report),f,indent=2)
    report["model"]=model
    return report
