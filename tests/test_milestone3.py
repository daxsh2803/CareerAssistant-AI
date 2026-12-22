import json
from backend import milestone3 as m3
from backend.jobs import load_jobs
from unittest.mock import patch

def sample():
 j=load_jobs()[0]; p={'full_name':'Test Student','skills':j['required_skills'][:1],'education':[],'projects':[],'experience':[],'certifications':[],'preferences':{}}
 return p,j

def test_gap_evidence():
 p,j=sample(); result=m3.gap_analysis(p,j)
 assert result['match']['job']['job_id']==j['job_id']
 assert all(g['why'] and g['recommendation'] for g in result['gaps'])
 assert any(g['category']=='Partially demonstrated skill' for g in result['gaps'])

def test_materials_reject_fabrication():
 p,j=sample()
 with patch.object(m3,'llm',side_effect=[json.dumps({'skills':[999,0,0],'projects':[0],'invented':'fake award'}),'Review bullets']):
  out=m3.materials(p,j)
 assert 'fake award' not in out['resume'] and 'fake award' not in out['cover_letter']
 assert p['skills'][0] in out['resume']

def test_interview_context():
 p,j=sample()
 with patch.object(m3,'llm',return_value='Practice questions') as call:
  assert m3.interview(p,j)=='Practice questions'
  assert 'gaps' in call.call_args.args[1]
