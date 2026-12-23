"""Frozen multi-label topics. Fit on seen creators only with complete, mature labels."""
from collections import Counter,defaultdict
import re,numpy as np,pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from lightgbm import LGBMRegressor
from semantic import text
D=pd.Timedelta(days=1)
TERMS='gaming minecraft valorant fortnite bgmi pubg roblox codm esport xbox playstation nintendo gta fifa mobile android iphone samsung poco iqoo oneplus laptop monitor budget gpu nvidia radeon ryzen intel headset headphones earbuds audio wireless keyboard mouse controller camera desk setup streaming review comparison unboxing giveaway sale student college coding python developer tutorial tech gadget'.split()
def labels(x,enc):
    ts=set(re.findall('[a-z0-9]+',text(x).lower()))&set(TERMS)
    if enc:ts.add('cluster-'+str(enc.cluster.get(text(x),enc.cluster.get(x.title,0))))
    return ts
class Scout:
    def __init__(self,groups,enc):
        self.enc=enc
        series=defaultdict(list)
        for c,g in groups.items():
            times=np.array([x.t.value for x in g],dtype='int64')
            for x in g:
                n=times.searchsorted((x.t-7*D).value,side='right')
                lift=np.log((x.views+1)/(np.median([v.views for v in g[n-10:n]])+1)) if n>=10 else np.nan
                for k in sorted(labels(x,enc)):series[k].append((x.t.value,c,lift))
        self.db={}
        for k,a in series.items():
            t,c,v=zip(*sorted(a))
            self.db[k]=(np.array(t),np.array(c),np.array(v))
    def panel(self,t,score=False):
        out={}
        stop=t.value
        for k,(dates,creators,lift) in self.db.items():
            i,j=np.searchsorted(dates,[stop-84*D.value,stop],side='right')
            ages=(stop-dates[i:j])/D.value
            weeks=np.bincount((ages//7).astype(int),minlength=12)
            n=sum(weeks[:4]);prev=sum(weeks[4:8])
            if n+prev<10:continue
            ids=creators[i:j]
            counts=Counter(ids[ages<28])
            z=lift[i:j][(ages<28)&(ages>=7)]
            angle=2*np.pi*t.dayofyear/365.25
            features=[np.log(n+5),n/(len(ids)/3+1),(weeks[0]*4+1)/(n+1),
             np.dot(weeks[:4],[1.5,.5,-.5,-1.5])/5,len(set(ids[ages<14]))/(1+len(set(ids[(ages>=14)&(ages<42)]))/2),
             sum((v/max(n,1))**2 for v in counts.values()),np.nanmedian(z) if np.isfinite(z).any() else 0,np.sin(angle),np.cos(angle)]
            target=None
            if score:
                first,last=np.searchsorted(dates,[t.value,(t+28*D).value],side='right')
                target=np.log((last-first+5)/(n+5))
            out[k]=(features,float((n+5)/(prev+5)),target)
        return out
    def fit(self,cut):
        origins=[cut-pd.Timedelta(nanoseconds=1)-i*7*D for i in range(4,64)]
        assert max(origins)+28*D<cut
        rows=[v for t in origins for v in self.panel(t,True).values()]
        if len(rows)<20:raise ValueError('Insufficient active topic history')
        X,_,y=zip(*rows)
        self.models=[make_pipeline(StandardScaler(),Ridge(alpha=12)).fit(X,y),LGBMRegressor(max_depth=3,num_leaves=7,n_estimators=60,random_state=42,n_jobs=1,verbosity=-1).fit(np.array(X),y)]
        return self
    def predict(self,t):
        panel=self.panel(t)
        if not panel:return {}
        a,b=self.models
        X=np.array([v[0] for v in panel.values()])
        p=.5*(a.predict(X)+b.booster_.predict(X,num_threads=1))
        return dict(zip(panel,np.exp(np.clip(p,-3,3)).tolist()))
    def evaluate(self,t):
        pred=self.predict(t)
        if len(pred)<10:return None
        panel=self.panel(t,True)
        def rank(f):return sorted(panel,key=lambda k:(-f(k),k))
        actual=set(rank(lambda k:panel[k][2])[:round(len(panel)*.2)])
        a=rank(pred.get)[:10];b=rank(lambda k:panel[k][1])[:10]
        return dict(forecast=a,momentum=b,hits=len(set(a)&actual),momentum_hits=len(set(b)&actual),random=2.0,active=len(panel),eligible=len(panel)>=50)
