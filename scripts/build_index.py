from backend.retrieval import Retriever
if __name__=='__main__':
    r=Retriever(); r.build(); print(f'Indexed {len(r.jobs)} jobs / {len(r.docs)} chunks')
