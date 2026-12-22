import json,csv
from backend.jobs import ROOT,clean
if __name__=='__main__':
    data,report=clean(json.loads((ROOT/'data/raw/jobs_raw.json').read_text(encoding='utf-8')))
    (ROOT/'data/processed/jobs_cleaned.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
    (ROOT/'data/reports/data_quality_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    if data:
        with (ROOT/'data/processed/jobs_cleaned.csv').open('w',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(data[0])); w.writeheader(); w.writerows(data)
    print(report)
