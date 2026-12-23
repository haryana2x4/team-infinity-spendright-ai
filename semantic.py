"""Fixed pretrained encoding. Learned transforms see only seen training examples."""
from pathlib import Path
import json,os,time,warnings,numpy as np,hashlib,re
from sklearn.decomposition import TruncatedSVD
from sklearn.cluster import MiniBatchKMeans
BRIEF='Budget gaming headset for students'
MODEL_NAME='sentence-transformers/all-MiniLM-L6-v2'
def text(x):
    title=str(x.title)
    low=title.lower()
    extra=[w for w in re.sub(r'\bembed_(?:video|image|link|quote|text)\b','',str(getattr(x,'tags',''))).split() if w.lower() not in low]
    return (title+' '+' '.join(extra)).strip() if extra else title
def unit(v):return v/max(1e-9,np.linalg.norm(v))
def drift(V):
    a,b=V[:-5],V[-5:]
    n=len(a)
    c_hist=unit(a.mean(0))
    d_cent=1.0-float(unit(b.mean(0))@c_hist)
    k=min(5,n)
    d_5nn=float(np.sort(1.0-b@a.T,axis=1)[:,:k].mean())
    if n>1:
        sub=a[-min(30,n):]
        s_aa=np.sort(1.0-sub@a.T,axis=1)
        self_5nn=float(s_aa[:,1:min(k+1,n)].mean())
        self_cent=1.0-float((a@c_hist).mean())
    else:
        self_5nn=self_cent=0.0
    return float((0.55*(d_5nn-self_5nn)+0.45*(d_cent-self_cent)+0.25*d_5nn)/1.25)
class Encoder:
    def __init__(self,groups,unseen,boundary,cache=Path('private')):
        rows=[x for g in groups.values() for x in g]
        training=[x for c,g in groups.items() if c not in unseen for x in g if x.t<boundary]
        assert len(training)>=36
        strings=sorted(set([BRIEF]+[x.title for x in rows]+[text(x) for x in rows]))
        cache.mkdir(exist_ok=True,parents=True)
        vec_path=cache/'embeddings_minilm.npy'
        key_path=cache/'embeddings_minilm_keys.json'
        cached={}
        if vec_path.exists() and key_path.exists():
            old_keys=json.loads(key_path.read_text(encoding='utf8'))
            old_vecs=np.load(vec_path,allow_pickle=False)
            if len(old_keys)==len(old_vecs):
                cached=dict(zip(old_keys,old_vecs))
        missing=[s for s in strings if s not in cached]
        if missing:
            import torch
            from sentence_transformers import SentenceTransformer
            n_threads=max(4, min(8, os.cpu_count() or 4))
            torch.set_num_threads(n_threads)
            model=SentenceTransformer(MODEL_NAME,device='cpu')
            model.max_seq_length=64
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                model[0].auto_model=torch.ao.quantization.quantize_dynamic(model[0].auto_model,{torch.nn.Linear},dtype=torch.qint8)
            t0=time.time()
            print(f'Encoding {len(missing):,} strings with {MODEL_NAME} INT8 ({n_threads} threads)...', flush=True)
            chunk=10000
            for start in range(0,len(missing),chunk):
                part=missing[start:start+chunk]
                vecs=model.encode(part,normalize_embeddings=True,batch_size=256,show_progress_bar=False).astype(np.float32)
                for s,v in zip(part,vecs):cached[s]=v
                if len(missing)>chunk:
                    print(f'  encoded {min(start+chunk,len(missing)):,}/{len(missing):,} ({time.time()-t0:.0f}s)', flush=True)
            all_keys=sorted(cached)
            all_vecs=np.stack([cached[k] for k in all_keys]).astype(np.float32)
            np.save(vec_path,all_vecs)
            key_path.write_text(json.dumps(all_keys),encoding='utf8')
        self.vec={s:cached[s] for s in strings}
        vectors=np.stack([self.vec[s] for s in strings])
        M=np.stack([self.vec[text(x)] for x in training])
        self.svd=TruncatedSVD(n_components=24,random_state=42).fit(M)
        self.kmeans=MiniBatchKMeans(n_clusters=35,random_state=42,n_init=3,batch_size=1024).fit(M)
        self.proj=dict(zip(strings,self.svd.transform(vectors)))
        self.cluster=dict(zip(strings,self.kmeans.predict(vectors)))
        self._gcache={}
    def _v(self,x):
        s=text(x)
        return self.vec[s] if s in self.vec else self.vec[x.title]
    def _mat(self,h):
        # Fast exact prefix cache keyed by creator id & first/last video_id
        if h:
            cid=getattr(h[0],'channel_id',None)
            key=(cid,len(h),h[0].video_id,h[-1].video_id)
            if cid is not None and key in self._gcache:
                return self._gcache[key]
        V=np.stack([self._v(x) for x in h])
        return V
    def prep_group(self,g):
        if not g:return
        cid=getattr(g[0],'channel_id',None)
        if cid is None:return
        M=np.stack([self._v(x) for x in g])
        self._gcache[('full',cid)]=(g,M)
    def features(self,h,post=None):
        cid=getattr(h[0],'channel_id',None) if h else None
        cached=self._gcache.get(('full',cid))
        if cached is not None and len(h)<=len(cached[0]) and cached[0][0].video_id==h[0].video_id and cached[0][len(h)-1].video_id==h[-1].video_id:
            V=cached[1][:len(h)]
        else:
            V=np.stack([self._v(x) for x in h])
        if post is None:
            return [float((V[-15:]@self.vec[BRIEF]).mean())]
        pt=text(post)
        target=self._v(post)
        proj=self.proj[pt] if pt in self.proj else self.proj[post.title]
        views=np.array([x.views for x in h])
        if len(views)<=6:
            order=np.argsort(views)
            top3=order[-3:];bot3=order[:3]
        else:
            top3=np.argpartition(views,-3)[-3:]
            bot3=np.argpartition(views,3)[:3]
        return [*proj,float(target@V[top3].mean(0)),float(target@V[bot3].mean(0)),float(target@unit(V.mean(0)))]
    def audit(self,h):return drift(np.stack([self.vec[x.title] for x in h]))
