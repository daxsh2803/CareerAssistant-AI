"""Optional historical corpus adapter. Execute only after source/usage review.
No inferred required skills or application links. Output is a review queue, not a live vacancy dataset.
"""
import argparse,re,json,datetime,requests
from collections import Counter
from backend.jobs import ROOT,clean
DATASET='emrekuruu/job-search-distill'
DOMAINS=[('Generative AI',r'\b(generative ai|llm|rag)\b'),('Data Analytics',r'\b(data analy|business intelligence|bi analy)'),('Machine Learning',r'\b(machine learning|data scien|ai engineer)'),('Cybersecurity',r'\b(cyber|security)'),('Frontend',r'\b(front.?end|react developer)'),('Backend',r'\b(back.?end|api developer)'),('Cloud',r'\b(cloud|devops)'),('Data Engineering',r'\b(data engineer|etl)'),('Design',r'\b(ui/ux|ux|product design)'),('Business Analytics',r'\b(business analy|operations analy)'),('Software',r'\b(software|developer|engineering)'),('Marketing',r'\b(marketing|seo)'),('Product',r'\b(product management|product analyst)')]
def domain(title):return next((name for name,regex in DOMAINS if re.search(regex,title,re.I)),None)
def main():
 p=argparse.ArgumentParser();p.add_argument('--acknowledge-source-terms',action='store_true');p.add_argument('--scan',type=int,default=15000);p.add_argument('--limit',type=int,default=180);a=p.parse_args()
 if not a.acknowledge_source_terms: p.error('Read dataset license and LinkedIn upstream terms before opting in.')
 if not 150<=a.limit<=200:p.error('Limit must be 150–200')
 rows=[]; counts=Counter(); seen=set()
 for offset in range(0,a.scan,100):
  res=requests.get('https://datasets-server.huggingface.co/rows',params={'dataset':DATASET,'config':'jobs','split':'train','offset':offset,'length':100},timeout=45);res.raise_for_status(); batch=res.json().get('rows',[])
  if not batch:break
  for item in batch:
   r=item['row'];title=str(r.get('title') or '');company=str(r.get('company') or '');description=str(r.get('description') or '');location=str(r.get('location') or '');url=r.get('job_url');cat=domain(title)
   if not cat or not re.search(r'\b(intern(?:ship)?|graduate|entry.level|junior|trainee|associate)\b',title,re.I) or not company or len(description)<100 or not isinstance(url,str) or not url.startswith(('https://','http://')):continue
   key=(title.casefold(),company.casefold(),location.casefold())
   if key in seen or counts[cat]>=25:continue
   seen.add(key); counts[cat]+=1
   rows.append({'job_title':title,'company':company,'domain':cat,'job_description':description,'location':location or None,'employment_type':'Internship' if re.search(r'\bintern(?:ship)?\b',title,re.I) else 'Entry-level candidate for review','source_url':url,'source_type':'historical','source_verification_status':'dataset_source_only_unverified','posting_status':'unknown','collection_date':datetime.date.today().isoformat(),'application_url':None})
   if len(rows)>=a.limit:break
  if len(rows)>=a.limit:break
 cleaned,report=clean(rows); path=ROOT/'data/raw/historical_review_queue.json';path.write_text(json.dumps(cleaned,indent=2),encoding='utf-8');print(f'Collected {len(cleaned)} historical records for manual review: {path}. No live status or skill requirements verified. Domain/title eligibility classifications are heuristic.')
 if len(cleaned)<150:print('Below required count; extend scan or supply other permission-reviewed sources.')
if __name__=='__main__':main()
