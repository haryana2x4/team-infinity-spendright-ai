"""Sparse TF-IDF centroid index, loaded once per process. Never mount the index as static files."""
from collections import Counter,defaultdict
import math,re,hashlib,json,time
from pathlib import Path
from fastapi import APIRouter,HTTPException
from pydantic import BaseModel,Field
router=APIRouter()
stop=set('and a an for to the in with on of our is by from budget new launch awareness'.split())
def terms(text):
    return [hashlib.sha256(w.encode()).hexdigest()[:24] for w in re.findall(r'\w+',text.casefold()) if w not in stop]
def unit(weights):
    n=math.hypot(*weights.values()) or 1
    return {w:v/n for w,v in weights.items()}
def index(docs):
    docs={k:[set(terms(t)) for t in v[-15:]] for k,v in docs.items()}
    df=Counter(w for a in docs.values() for w in set().union(*a))
    idf={w:1+math.log((len(docs)+1)/(n+1)) for w,n in df.items()}
    ix=defaultdict(list)
    for k,a in docs.items():
        vec=Counter();mask=Counter()
        for i,title in enumerate(a):
            vec.update(unit({w:idf[w] for w in title}))
            for w in title:mask[w]|=1<<i
        for w,v in unit(vec).items():ix[w].append([k,v,mask[w]])
    return dict(idf=idf,ix=ix,length={k:len(a) for k,a in docs.items()})
def score(db,brief,avoid):
    start=time.perf_counter()
    scores=dict.fromkeys(db['length'],0.0);hits=Counter();excluded=Counter()
    q=unit({w:db['idf'][w] for w in terms(brief) if w in db['idf']})
    for w,weight in q.items():
        for k,v,m in db['ix'][w]:
            scores[k]+=v*weight;hits[k]|=m
    for w in set(terms(avoid)):
        for k,v,m in db['ix'].get(w,()):excluded[k]|=m
    return dict(semantic=scores,matched=[k for k,m in hits.items() if m.bit_count()>=.25*db['length'][k]],
                unsafe=[k for k,m in excluded.items() if m.bit_count()>.15*db['length'][k]],ms=round((time.perf_counter()-start)*1000,3))
path=Path(__file__).resolve().parents[1]/'public/studio.json'
snapshot=json.loads(path.read_text(encoding='utf8')) if path.exists() else {}
class Query(BaseModel):
    brief:str=Field(min_length=1,max_length=250)
    avoid:str=Field(default='',max_length=500)
@router.get('/api/studio')
def studio():
    if snapshot.get('schema')!='kaelix-derived-1':raise HTTPException(404,'Approved snapshot pending')
    return snapshot['display']
@router.post('/api/brief-scores')
def match(q:Query):
    studio()
    return score(snapshot['index'],q.brief,q.avoid)
