import importlib.util,sys
from backend.jobs import load_jobs
from backend.retrieval import Retriever,INDEX
if __name__=='__main__':
 r=Retriever();print('Python',sys.version);print('Jobs',len(r.jobs),'prepared chunks',len(r.docs));print('Model',r.signature);print('Embedding library installed:',bool(importlib.util.find_spec('sentence_transformers')));print('Index manifest:',(INDEX/'manifest.json').exists())
