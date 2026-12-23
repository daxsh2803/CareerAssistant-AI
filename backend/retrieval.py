"""Persistent exact cosine vector index (NumPy), BM25 and reciprocal rank fusion."""
import os,re,json,hashlib,math
from collections import Counter
from pathlib import Path
import numpy as np
from .jobs import ROOT,load_jobs
MODEL=os.getenv('EMBEDDING_MODEL','sentence-transformers/all-MiniLM-L6-v2')
INDEX=ROOT/'storage/vector_index'
def tokens(s): return re.findall(r'[\w+#.]+',s.casefold())
def documents(jobs):
    out=[]
    for j in jobs:
        prefix=f"{j['job_title']} | {j['company']} | {j['domain']} | {j['location'] or ''} | {j['work_mode'] or ''}"
        sections=[j['job_description'],'Required: '+', '.join(j['required_skills'])+'; Preferred: '+', '.join(j['preferred_skills']), 'Responsibilities: '+'; '.join(j['responsibilities'])+'; Qualifications: '+'; '.join(j['qualifications'])+'; '+(j['education_requirements'] or '')+'; '+(j['experience_requirements'] or '')]
        for s in sections:
            words=s.split()
            for i in range(0,len(words),140): out.append({'job_id':j['job_id'],'text':prefix+' | '+' '.join(words[i:i+160]),'source_url':j.get('source_url')})
    return out
class Retriever:
    def __init__(self,jobs=None):
        self.jobs=jobs if jobs is not None else load_jobs(); self.byid={j['job_id']:j for j in self.jobs}; self.docs=documents(self.jobs)
        self.signature=hashlib.sha256(json.dumps([MODEL,self.docs],sort_keys=True).encode()).hexdigest(); self.model=None; self.vectors=None
        self.counts=[Counter(tokens(d['text'])) for d in self.docs]; self.lengths=[sum(c.values()) for c in self.counts]; self.df=Counter(t for c in self.counts for t in c); self.avg=sum(self.lengths)/max(1,len(self.counts)); self.idf={t:math.log(1+(len(self.docs)-f+.5)/(f+.5)) for t,f in self.df.items()}; self.length_norm=[1.5*(.25+.75*dl/max(1,self.avg)) for dl in self.lengths]
    def build(self):
        from fastembed import TextEmbedding
        self.model=TextEmbedding(model_name=MODEL); INDEX.mkdir(parents=True,exist_ok=True)
        raw=np.array(list(self.model.embed([d['text'] for d in self.docs],batch_size=32)),dtype='float32')
        norms=np.linalg.norm(raw,axis=1,keepdims=True); norms[norms==0]=1.0
        self.vectors=raw/norms
        np.save(INDEX/'vectors.tmp.npy',self.vectors); (INDEX/'vectors.tmp.npy').replace(INDEX/'vectors.npy'); (INDEX/'manifest.json').write_text(json.dumps({'signature':self.signature,'chunks':len(self.docs),'model':MODEL,'jobs':len(self.jobs)}))
    def load(self):
        if self.vectors is not None: return
        try:
            manifest=json.loads((INDEX/'manifest.json').read_text()); vectors=np.load(INDEX/'vectors.npy',allow_pickle=False)
            if manifest['signature']!=self.signature or vectors.ndim!=2 or len(vectors)!=len(self.docs) or not np.isfinite(vectors).all(): raise ValueError('Index mismatch')
        except (OSError,ValueError,KeyError): raise RuntimeError('Semantic index missing or stale. Run python -m scripts.build_index first.')
        from fastembed import TextEmbedding
        self.model=TextEmbedding(model_name=MODEL); self.vectors=vectors
    def search(self,query,filters=None,mode='hybrid',limit=20):
        filters=filters or {}; ids=[i for i,d in enumerate(self.docs) if all(not v or str(v).casefold() in str(self.byid[d['job_id']].get(k,'')).casefold() for k,v in filters.items())]
        if not ids: return []
        n=len(self.docs); q=set(tokens(query)); lexical={}
        for i in ids:
            c=self.counts[i]; dl=self.lengths[i]; lexical[i]=sum(self.idf[t]*c[t]*2.5/(c[t]+self.length_norm[i]) for t in q if c[t])
        dense={}
        if mode!='keyword':
            self.load(); qv=np.array(next(self.model.embed([query])),dtype='float32'); nrm=np.linalg.norm(qv); vec=qv/nrm if nrm else qv; dense=dict(zip(ids,map(float,self.vectors[ids]@vec)))
        def parent_rank(values):
            best={}
            for i in sorted(values,key=lambda i:(-values[i],i)):
                if values is lexical and values[i]<=0: continue
                best.setdefault(self.docs[i]['job_id'],i)
            return best
        l=parent_rank(lexical); d=parent_rank(dense); scores=Counter()
        if mode!='semantic':
            for r,k in enumerate(l,1): scores[k]+=1/(60+r)
        if mode!='keyword':
            for r,k in enumerate(d,1): scores[k]+=1/(60+r)
        return [{'job':self.byid[k],'hybrid_score':scores[k],'semantic_score':dense.get(d.get(k)),'lexical_score':lexical.get(l.get(k)),'chunks':[self.docs[i] for i in dict.fromkeys([d.get(k),l.get(k)]) if i is not None]} for k in sorted(scores,key=lambda k:(-scores[k],k))[:limit]]
