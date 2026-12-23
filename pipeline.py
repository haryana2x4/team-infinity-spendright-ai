"""Private development data only. The caller must withhold final rows."""
import json, random, re, subprocess, math
from collections import Counter
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as Tree
from sklearn.linear_model import Ridge
from threadpoolctl import threadpool_limits
D=pd.Timedelta(days=1)
ENC=None
def prepare(df,end):
    # Accept only pre-final records. Determine cohort before the final window.
    z=df.copy()
    z['t']=pd.to_datetime(z.published_at_utc,utc=True,format='mixed')
    if z.t.isna().any() or (z.t>=end-56*D).any():
        raise ValueError('Provide only pre-final development rows')
    for col in ['views','duration_sec','subscriber_count']:
        if not np.isfinite(z[col]).all() or (z[col]<0).any(): raise ValueError(col)
    if z[['channel_id','video_id']].isna().any().any(): raise ValueError('missing IDs')
    z=z[(z.views>=0)&(z.duration_sec>0)].drop_duplicates('video_id').sort_values(['t','video_id'])
    z['title']=z.title.fillna('').astype(str)
    for k in ['tags','channel_title']:
        if k not in z:z[k]=''
        z[k]=z[k].fillna('').astype(str)
    groups={}
    for c,g in z.groupby('channel_id'):
        if not re.fullmatch('[A-Za-z0-9_-]{1,64}',str(c)) or g.subscriber_count.nunique()!=1:
            raise ValueError('Use stable pseudonyms and one subscriber snapshot')
        if len(g)>=40 and g.t.max()-g.t.min()>=365*D: groups[str(c)]=list(g.itertuples())
    return groups

def history(g,t):
    return [x for x in g if x.t<=t-7*D]

def features(h,t,post=None):
    assert len(h)>=3 and all(x.t<=t-7*D for x in h)
    u=h[-10:]
    v=np.array([x.views for x in u],float)
    usual=float(np.median(v))
    log=np.log1p(v)
    short=np.mean([x.duration_sec<=180 for x in u])
    f=[np.log1p(usual),log.mean(),log.std(),np.ptp(log),*list(log[-3:]-np.log1p(usual)),
       np.median(log[-3:])-np.median(log[:3]),short,len(h),sum(x.t>t-35*D for x in h),(t-h[-1].t)/D]
    shorts=[x.views for x in h if x.duration_sec<=180]
    longs=[x.views for x in h if x.duration_sec>180]
    ratio=math.log((np.median(shorts)+1)/(np.median(longs)+1)) if shorts and longs else 0.
    f.extend([ratio, np.percentile(log,75)-np.percentile(log,25),np.mean(v)/(usual+1)])
    if ENC is not None:f.extend(ENC.features(h,post))
    if post is not None:
        assert post.t==t
        title=post.title
        mismatch=float(post.duration_sec<=180)-short
        f.extend([abs(mismatch),mismatch*ratio,len(title.split()),sum(c.isdigit() for c in title),sum(c.isupper() for c in title)/max(len(title),1),
                  *[int(k in title.lower()) for k in ('review',' vs ','best','price','₹','!')],len(str(getattr(post,'tags','')).split()),
                  int(t>=pd.Timestamp('2025-03-31',tz='UTC')),int(t>=pd.Timestamp('2026-08-24',tz='UTC'))])
        f.extend([np.log1p(post.duration_sec),float(post.duration_sec<=180)-short,len(post.title),
                  int('?' in post.title),t.dayofweek,t.hour])
    return f,usual

def samples(groups,unseen,cut,post=True):
    rows=[]
    for c,g in groups.items():
        if c in unseen:continue
        if ENC is not None and hasattr(ENC,'prep_group'):ENC.prep_group(g)
        times=np.array([x.t.value for x in g],dtype='int64')
        for x in g:
            if x.t>=cut:continue
            n=int(times.searchsorted((x.t-7*D).value,side='right'))
            if n<10:continue
            h=g[:n]
            f,u=features(h,x.t,x if post else None)
            rows.append((x.t,c,f,math.log((x.views+1)/(u+1))))
    if not rows:raise ValueError('No eligible history')
    return pd.DataFrame(rows,columns=['t','id','f','y'])

class Model:
    def __init__(self,rows,cut):
        # Mature labels between blocks. Final 7 days are purged.
        train=rows[rows.t<cut-63*D]
        tune=rows[(rows.t>=cut-56*D)&(rows.t<cut-35*D)]
        cal=rows[(rows.t>=cut-28*D)&(rows.t<cut-7*D)]
        if min(map(len,[train,tune,cal]))<10:raise ValueError('Need >=10 rows per block')
        assert train.t.max()+7*D<tune.t.min() and tune.t.max()+7*D<cal.t.min() and cal.t.max()+7*D<cut
        X=np.stack(train.f);y=train.y.to_numpy()
        self.base=np.quantile(y,[.1,.9])
        from lightgbm import LGBMRegressor
        from catboost import CatBoostRegressor
        from scipy.optimize import minimize
        def tree(loss,alpha=.9):
            return LGBMRegressor(objective=loss,alpha=alpha,num_leaves=15,n_estimators=85,learning_rate=.045,random_state=42,n_jobs=1,verbosity=-1,deterministic=True,force_col_wise=True).fit(X,y)
        self.models=[tree('regression_l1'),CatBoostRegressor(iterations=90,depth=5,loss_function='MAE',random_seed=42,thread_count=1,verbose=False,allow_writing_files=False).fit(X,y),Ridge(alpha=50).fit(X,y)]
        self.bounds=[tree('quantile',.1),tree('quantile',.9)]
        Z=self.points(np.stack(tune.f))
        result=minimize(lambda w:np.abs(tune.y.to_numpy()-Z@w).mean(),np.ones(3)/3,method='SLSQP',bounds=[(0,1)]*3,constraints={'type':'eq','fun':lambda w:w.sum()-1})
        if not result.success:raise ValueError('Blend fit failed')
        self.w=(result.x/result.x.sum()).tolist()
        # Smearing residuals come exclusively from the training block.
        self.smear=float(np.mean(np.exp(np.clip(y-self.points(X)@self.w,-3,3))))
        lo,hi=self.interval(np.stack(cal.f))
        e=np.maximum(lo-cal.y,cal.y-hi)
        self.q=max(0,float(np.sort(e)[math.ceil(.8*(len(e)+1))-1]))
        self.sizes=list(map(len,[train,tune,cal]))
    def points(self,X):
        return np.column_stack([self.models[0].booster_.predict(X,num_threads=1),self.models[1].predict(X,thread_count=1),self.models[2].predict(X)])
    def interval(self,X):
        return np.sort([m.booster_.predict(X,num_threads=1) for m in self.bounds],axis=0)
    def predict(self,X):
        l,h=self.interval(X)
        return np.column_stack([self.points(X)@self.w,l-self.q,h+self.q])

def tokens(s):
    return set(re.findall(r'\b[a-z]{4,}\b',s.lower()))-set('this from that with your what have will about'.split())

def signals(h,t):
    lv=np.log1p([x.views for x in h])
    days_asc=np.array([(x.t-h[0].t)/D for x in h],dtype=float)
    n=len(h)
    p1=np.concatenate([[0.0],np.cumsum(lv)])
    p2=np.concatenate([[0.0],np.cumsum(lv*lv)])
    tot1,tot2=float(p1[-1]),float(p2[-1])
    burst=0.0
    for i in range(n-1):
        j=int(np.searchsorted(days_asc,days_asc[i]+14.0,side='left'))
        cnt=j-i
        if cnt<2 or cnt>n-6:continue
        w1=float(p1[j]-p1[i]);w_mean=w1/cnt
        o_cnt=n-cnt;o1=tot1-w1;o2=tot2-float(p2[j]-p2[i])
        o_mean=o1/o_cnt
        o_std=max(0.25,math.sqrt(max(0.0,o2/o_cnt-o_mean*o_mean)))
        ib=max(0,int(np.searchsorted(days_asc,days_asc[i]-45.0,side='left')))
        ja=min(n,int(np.searchsorted(days_asc,days_asc[j-1]+45.0,side='right')))
        loc=[]
        if i-ib>=3:loc.append(w_mean-float(p1[i]-p1[ib])/(i-ib))
        if ja-j>=3:loc.append(w_mean-float(p1[ja]-p1[j])/(ja-j))
        eff=min(w_mean-o_mean,min(loc)) if len(loc)==2 else (w_mean-o_mean)
        t_stat=(eff/o_std)*math.sqrt(cnt)
        if np.sum(lv[i:j]>o_mean+0.35)<2:t_stat*=0.45
        if t_stat>burst:burst=t_stat
    gaps=np.sort(np.diff(days_asc))
    span=max(1.0,float(days_asc[-1]-days_asc[0]))
    mg=float(gaps[-1]) if len(gaps) else 0.0
    sec=float(gaps[-2]) if len(gaps)>=2 else 0.0
    mean_ex=float(np.mean(gaps[:-1])) if len(gaps)>=2 else 1.0
    gap=math.log1p(mg/(sec+1.0))*(0.4+mg/span)+0.35*math.log1p(mg/(mean_ex+1.0))*(mg/span)
    old=set().union(*(tokens(x.title) for x in h[:-5]))
    recent=set().union(*(tokens(x.title) for x in h[-5:]))
    drift=len(recent-old)/max(1,len(recent))
    if ENC is not None:drift=ENC.audit(h)
    ages=np.array([(t-7*D-x.t)/D for x in h],dtype=float)
    counts=np.histogram(ages,bins=np.arange(max(1,int(ages.max()/28))+1)*28)[0]
    fill=[float(np.mean(np.minimum(counts,k))) for k in (1,2,3)]
    return [burst,gap,drift],fill

def audit_scores(S):
    S=np.asarray(S,dtype=float)
    med=np.median(S,axis=0)
    hi=(np.quantile(S,0.85,axis=0)-med)/1.0364
    z=(S-med)/np.maximum(hi,[0.25,0.08,0.04])
    return z,z.max(axis=1)+0.10*np.maximum(z,0).sum(axis=1)

def build_pool(groups,t,model,vocab,scout=None):
    hs={c:history(g,t) for c,g in groups.items()}
    hs={c:h for c,h in hs.items() if len(h)>=10}
    if not hs:return []
    recent,prior=Counter(),Counter()
    for h in hs.values():
        for x in h:
            if x.t>t-63*D:(recent if x.t>t-35*D else prior).update(tokens(x.title)&vocab)
    topics={w:(recent[w]+5)/(prior[w]+5) for w in vocab if recent[w]+prior[w]>=10}
    if scout:
        from trend import labels
        topics=scout.predict(t)
    F,U=zip(*(features(h,t) for h in hs.values()))
    pred=model.predict(np.stack(F))
    S,fill=zip(*(signals(h,t) for h in hs.values()))
    z,comp=audit_scores(S)
    pool=[]
    for i,(c,h) in enumerate(hs.items()):
        titles=[x.title for x in h[-15:]]
        matched=sorted(set().union(*map(tokens,titles))&topics.keys())
        if scout:matched=sorted(set().union(*(labels(x,ENC) for x in h[-15:]))&topics.keys())
        if matched:
            top_m=sorted([topics[w]-1.0 for w in matched],key=abs,reverse=True)[:3]
            trend=float(np.clip(1.0+0.25*np.mean(top_m),.90,1.25))
        else:trend=1.0
        a=float(comp[i])
        trust=1.0/(1.0+math.exp(min(500.0,1.5*(a-3.6))))
        v,lo,hi,bl,bh=np.maximum(0,(U[i]+1)*np.exp(np.clip([*pred[i],*model.base],-15,15))-1).tolist()
        # Creator-specific causal empirical smearing (captures arithmetic mean vs median skewness)
        hist_v=np.array([x.views for x in h[-20:]],dtype=float)
        c_skew=float(np.clip((np.mean(hist_v)+1.0)/(np.median(hist_v)+1.0),0.85,1.85))
        eff_smear=0.5*model.smear+0.5*c_skew
        v=max(0,(v+1)*eff_smear-1)
        lo=min(v,max(0,(lo+1)*eff_smear-1))
        hi=max(v,max(0,(hi+1)*eff_smear-1))
        similarity=ENC.features(h)[0] if ENC is not None else 0.
        unsafe=sum(bool(re.search(r'\b(?:bloody|gore|dismemberment|violent|nsfw|explicit|adult|beheading|torture|slur|hate speech)\b',title,re.I)) for title in titles)/len(titles)
        label=['14-day burst','posting gap','last-five topic drift'][int(np.argmax(z[i]))]
        pool.append(dict(id=c,subs=int(h[-1].subscriber_count),active=sum(t-28*D<x.t<=t for x in groups[c]),semantic=similarity,unsafe=unsafe,
            titles=titles,fill=fill[i],trend=trend,veto=a>5.0,trust=trust,flag=f'Largest audit signal: {label} ({a:.2f} composite)',
            v=v,lo=lo,hi=hi,usual=U[i],baseLo=bl,baseHi=bh))
    return pool

def assess(groups,ids,start,stop,model,cold=False):
    samples_eval=[]
    for c in sorted(ids):
        g=groups[c]
        for x in g:
            if not start<=x.t<stop:continue
            h=history(g,x.t)
            if len(h)<10:continue
            f,u=features(h[-3:] if cold else h,x.t,x)
            samples_eval.append((c,f,math.log((x.views+1)/(u+1))))
    if not samples_eval:return None
    ids,X,y=zip(*samples_eval)
    a,l,h=model.predict(np.stack(X)).T
    y=np.array(y);err=abs(a-y)
    delta=pd.DataFrame(dict(c=ids,d=abs(y)-err)).groupby('c').d.agg(['sum','size']).to_numpy()
    draws=delta[np.random.default_rng(42).integers(len(delta),size=(1000,len(delta)))].sum(axis=1)
    return dict(n=len(y),creators=len(delta),mae=float(err.mean()),usual_mae=float(abs(y).mean()),
                ci=np.quantile(draws[:,0]/draws[:,1],[.025,.975]).tolist(),coverage=float(np.mean((l<=y)&(y<=h))),
                width=float(np.mean(h-l)),baseline_width=float(np.ptp(model.base)))

def compare(pool,groups,t):
    outcomes={c:[int(x.views) for x in g if t<x.t<=t+28*D] for c,g in groups.items()}
    return json.loads(subprocess.check_output(['node','compare.js'],input=json.dumps(dict(pool=pool,outcomes=outcomes)).encode()))

def develop(groups,unseen,final,rich=False,is_final=False,baseline=None):
    global ENC
    # Independent practice window, entirely before Final.
    cut=final-56*D if is_final else final-57*D
    ENC=None
    if rich:
        from semantic import Encoder
        ENC=Encoder(groups,unseen,cut-63*D)
    with threadpool_limits(limits=1):
        result,post=_develop_body(groups,unseen,final,cut,rich,is_final)
    if baseline is not None:
        result['metrics']['llm']=baseline(post)
    return result

def _develop_body(groups,unseen,final,cut,rich,is_final):
    train={c:g for c,g in groups.items() if c not in unseen}
    rows=[samples(train,unseen,cut,m) for m in [True,False]]
    assert all(not set(r.id)&unseen and r.t.max()<cut for r in rows)
    post,plan=[Model(r,cut) for r in rows]
    vocab=set(w for w,n in Counter(w for g in train.values() for x in g if x.t<cut-7*D for w in sorted(tokens(x.title))).most_common(90))
    eval_groups=groups if is_final else train
    scout=None
    if rich:
        from trend import Scout
        scout=Scout(train,ENC).fit(cut)
        if is_final:
            view=Scout(groups,ENC)
            view.models=scout.models
            scout=view
    metrics={'seen':assess(train,train,cut,final,post),'blocks':post.sizes,'weights':[post.w,plan.w]}
    # Keep unseen creators out of every development metric.
    from stress import audit_trials,topic_test,corrupt
    if is_final:
        metrics['unseen']=assess(groups,unseen,cut,final,post)
        metrics['cold3']=assess(groups,unseen,cut,final,post,True)
    metrics['audit_draws']=audit_trials(eval_groups,cut,seed=7042 if is_final else 1042,details=True)
    metrics['smear']=plan.smear
    metrics['topics']={}
    metrics['poison']={}
    dates={}
    for i in range(5):
        t=cut+i*7*D
        pool=build_pool(eval_groups,t,plan,vocab,scout)
        dates[str(t)]=compare(pool,eval_groups,t)
        metrics['topics'][str(t)]=scout.evaluate(t) if scout else topic_test(train,vocab,t)
        eligible=json.loads(subprocess.check_output(['node','eligible.js'],input=json.dumps(pool).encode()))
        if len(eligible)>=50:
            clean={c:history(eval_groups[c],t) for c in eligible}
            poisoned,bad=corrupt(clean,random.Random((4042 if is_final else 2042)+i),round(.2*len(clean)))
            if poisoned:
                # Keep the original eligibility decision fixed across all methods.
                alt=build_pool(poisoned,t,plan,vocab,scout)
                original={c['id']:c for c in pool}
                if len(alt)==len(clean):
                    for c in alt:
                        for key in ['titles','active','semantic','unsafe']:c[key]=original[c['id']][key]
                    metrics['poison'][str(t)]=compare(alt,{c:[] if c in bad else g for c,g in eval_groups.items()},t)
    metrics['dates']=dates
    back='Development only · incomplete feasible comparisons'
    if all(d[n] for d in dates.values() for n in ['full','mostFollowed']):
        def total(n,key):return sum(d[n][key] for d in dates.values())
        v,w=[total(n,'views') for n in ['full','mostFollowed']]
        if v and w:
            diff=1000*(total('full','spend')/v-total('mostFollowed','spend')/w)
            back=f'Development only · 5 overlapping dates · {v:,} vs {w:,} views · difference {v-w:+,} views and ₹{diff:+,.2f} per 1,000 views.'
    if is_final:
        back=back.replace('Development only','Frozen evaluation')
    return dict(pool=pool,date=str(t),backtest=back,metrics=metrics,checks='Development split assertions passed. Snapshot counts remain a limitation.'),post
