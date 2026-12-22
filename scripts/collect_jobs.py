"""Import a permission-reviewed JSON export. Never infer requirements or currentness."""
import argparse,json
from backend.jobs import ROOT,Job
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('file',help='JSON array mapped to Job schema; review license and provenance first'); a=p.parse_args()
    rows=json.load(open(a.file,encoding='utf-8')); jobs=[Job.model_validate(r).model_dump() for r in rows]
    (ROOT/'data/raw/jobs_raw.json').write_text(json.dumps(jobs,indent=2),encoding='utf-8'); print('Imported',len(jobs),'records; run cleaning next.')
