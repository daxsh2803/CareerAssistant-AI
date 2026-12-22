import json,math
from pathlib import Path
from backend.jobs import ROOT,load_jobs
from backend.retrieval import Retriever
from backend.scoring import compare,rank_matches
P=ROOT/'evaluation'
def read():return json.loads((P/'sample_profiles.json').read_text()),json.loads((P/'ground_truth.json').read_text())
def metrics(ranked,truth):
 ids=[x['job_id'] if 'job_id' in x else x['job']['job_id'] for x in ranked]; rel=lambda i:truth.get(i,0)>=2
 def dcg(vals):return sum((2**v-1)/math.log2(i+2) for i,v in enumerate(vals))
 ideal=dcg(sorted(truth.values(),reverse=True)[:10]); actual=dcg([truth.get(i,0) for i in ids[:10]])
 return {'precision@5':sum(rel(i) for i in ids[:5])/5,'precision@10':sum(rel(i) for i in ids[:10])/10,'recall@10':sum(rel(i) for i in ids[:10])/max(1,sum(v>=2 for v in truth.values())),'mrr':next((1/(i+1) for i,j in enumerate(ids) if rel(j)),0),'ndcg@10':actual/ideal if ideal else 0}
def evaluate(mode,matching=False):
 profiles,truth=read();r=Retriever();out=[]
 if set(next(iter(truth.values())))!=set(r.byid):raise RuntimeError('Ground truth must be reviewed and regenerated for changed dataset')
 for p in profiles:
  results=r.search(p['query'],mode=mode,limit=60)
  if matching:results=rank_matches([compare(p,x['job']) for x in results])
  out.append(metrics(results,truth[p['id']]))
 return {'profiles':len(out),'metrics':{k:round(sum(x[k] for x in out)/len(out),6) for k in out[0]},'labels':'Author-defined role-title/domain relevance heuristic, not human-annotated or derived from match scores','dataset':'synthetic scenarios only','mode':mode,'reranked':matching}
def execute(matching=False):
 result={}
 for mode in ['keyword','semantic','hybrid']:
  try:result[mode]=evaluate(mode,matching)
  except (RuntimeError,ImportError,OSError) as e:result[mode]={'status':'not executed','reason':str(e)}
 path=P/'results'/('matching_metrics.json' if matching else 'retrieval_metrics.json');path.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
