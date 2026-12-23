"""Development diagnostics. Artificial perturbations are isolated from the source."""
import random
import numpy as np
from pipeline import history,signals,audit_scores,tokens,build_pool,compare,D,Counter

def corrupt(clean,rng,count):
    keys=rng.sample(sorted(clean),count)
    altered=dict(clean)
    for i,c in enumerate(keys):
        g=list(clean[c])
        if i<int(.3*count):
            pairs=[j for j in range(len(g)-1) if g[j+1].t-g[j].t<14*D]
            if not pairs:return None,None
            start=g[rng.choice(pairs)].t
            g=[x._replace(views=5*x.views) if start<=x.t<start+14*D else x for x in g]
        elif i<int(.6*count):
            n=len(g)//3
            j=rng.randint(1,len(g)-n-1)
            del g[j:j+n]
        else:
            def terms(a):return set().union(*(tokens(x.title) for x in a[-5:]))
            w=terms(g)
            other=min((k for k in sorted(clean) if k!=c),key=lambda k:len(w&terms(clean[k])))
            for j in range(-5,0):g[j]=g[j]._replace(title=clean[other][j].title,tags=getattr(clean[other][j],'tags',''))
        altered[c]=g
    return altered,keys

def jump(g):
    times=np.array([x.t.value for x in g],dtype='int64')
    views=np.array([x.views for x in g],dtype='float64')
    ratios=[]
    for i,t_val in enumerate(times):
        n=int(times.searchsorted(t_val-7*D.value,side='right'))
        if n>=10:ratios.append((views[i]+1)/(float(np.median(views[n-10:n]))+1))
    return max((min(a,b) for a,b in zip(ratios,ratios[1:])),default=0)

def audit_trials(groups,t,seed=1042,details=False):
    rng=random.Random(seed)
    clean={c:history(g,t) for c,g in groups.items() if len(history(g,t))>=20}
    if len(clean)<50:return None
    results=[]
    for i in range(20):
        a,bad=corrupt({c:clean[c] for c in rng.sample(sorted(clean),50)},rng,10)
        if a is None:return None
        S=np.array([signals(g,t)[0] for g in a.values()])
        _,score=audit_scores(S)
        def caught(s):
            picked=set(np.array(list(a))[np.argsort(s)[-10:]])
            return [len(picked&set(ids)) for ids in [bad,bad[:3],bad[3:6],bad[6:]]]
        results.append([caught(score),caught([jump(g) for g in a.values()])])
    if details:
        mean=np.array(results).mean(axis=0)
        return dict(columns=['total','burst','gap','swap'],auditor=mean[0].tolist(),jump=mean[1].tolist(),draws=results)
    return np.array(results)[:,:,0].tolist()

def topic_test(groups,vocab,t):
    # Publication counts need no views.
    origin=t
    counts=[Counter() for _ in range(3)]
    for g in groups.values():
        for x in g:
            for i in range(3):
                if origin+(i-2)*28*D<x.t<=origin+(i-1)*28*D:counts[i].update(tokens(x.title)&vocab)
    old,now,next_=counts
    active=sorted(w for w in vocab if old[w]+now[w]>=10)
    if len(active)<10:return None
    def rank(a,b):return sorted(active,key=lambda w:-(a[w]+5)/(b[w]+5))
    top=set(rank(next_,now)[:max(1,round(.2*len(active)))])
    picks=rank(now,old)[:10]
    return dict(momentum=picks,hits=len(set(picks)&top),random=10*len(top)/len(active))
