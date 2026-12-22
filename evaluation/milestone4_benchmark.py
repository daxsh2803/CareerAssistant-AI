"""Repeatable local benchmark; no provider calls or claimed live quality."""
import json,time,statistics,tracemalloc
from backend.retrieval import Retriever
from backend.jobs import ROOT
from evaluation.benchmark import read,metrics,evaluate

def main():
    profiles,_=read();r=Retriever(); timings=[]
    tracemalloc.start()
    for _ in range(3):
        for p in profiles:
            start=time.perf_counter();r.search(p['query'],mode='keyword',limit=10);timings.append((time.perf_counter()-start)*1000)
    _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    report={'jobs':len(r.jobs),'chunks':len(r.docs),'keyword_queries':len(timings),'median_ms':round(statistics.median(timings),3),'p95_ms':round(sorted(timings)[int(.95*len(timings))-1],3),'peak_traced_query_bytes':peak,'retrieval':evaluate('keyword'),'matching':evaluate('keyword',True),'limits':'Warm in-process keyword retrieval under tracemalloc; not HTTP, semantic, Groq, or load test. Labels are synthetic heuristics.'}
    (ROOT/'evaluation/results/milestone4_benchmark.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
