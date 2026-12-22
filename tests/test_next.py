import json
import pytest
from fastapi.testclient import TestClient
import database
from backend.main import app
from backend.jobs import load_jobs,clean,norm
from backend.scoring import compare
from backend.retrieval import Retriever
@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(database,'DB',tmp_path/'test.db')
    with TestClient(app) as c:yield c

def new(client):
    r=client.post('/api/profiles',json={'full_name':'Test Student','email':'student@example.com'});assert r.status_code==201,r.text;return r.json()['id']

def test_dataset():
    jobs=load_jobs();assert len(jobs)==180;assert len({j['job_id'] for j in jobs})==180;assert all(j['source_type']=='synthetic' and not j['application_url'] for j in jobs); cleaned,report=clean(jobs+[jobs[0]]);assert len(cleaned)==180 and report['duplicates']==1

def test_aliases():assert norm('JS')=='javascript' and norm('Java')!='javascript' and norm('SQL')!=norm('MySQL')

def test_scoring():
    j=load_jobs()[0];p={'skills':['Python','SQL'],'projects':[]};a=compare(p,j);b=compare({**p,'skills':['Python','SQL','Excel']},j);assert b['score']>=a['score'];assert compare(p,j)==a;assert a['components']['experience'] is None

def test_retrieval():
    r=Retriever(); found=r.search('Python SQL Excel',mode='keyword',limit=10);assert found;assert len({x['job']['job_id'] for x in found})==len(found);assert all(x['semantic_score'] is None for x in found)

def test_profile_and_matching(client):
    cid=new(client);r=client.patch(f'/api/profiles/{cid}',json={'skills':['Python','SQL','Excel'],'projects':[{'name':'Reports','technologies':['SQL']}]});assert r.status_code==200,r.text; assert r.json()['version']==2
    r=client.post('/api/matching',json={'candidate_id':cid,'mode':'keyword'});assert r.status_code==200,r.text;session=r.json(); scores=[(x['eligibility'] not in ('conflict','review'),x['ranking_score']) for x in session['results']];assert scores==sorted(scores,reverse=True); assert not client.get('/api/matching/'+session['session_id']).json()['stale'];client.patch(f'/api/profiles/{cid}',json={'skills':['React']});assert client.get('/api/matching/'+session['session_id']).json()['stale'];assert client.get(f'/api/dashboard/{cid}').json()['matches']==[]

def test_swipe_and_undo(client):
    cid=new(client);jid=load_jobs()[0]['job_id'];body={'candidate_id':cid,'job_id':jid,'action':'save'};assert client.post('/api/discovery/swipe',json=body).status_code==200;assert len(client.get(f'/api/saved/{cid}').json())==1;assert client.post(f'/api/discovery/{cid}/undo').status_code==200;assert client.get(f'/api/saved/{cid}').json()==[]

def test_application_calendar(client):
    cid=new(client);jid=load_jobs()[0]['job_id'];body={'candidate_id':cid,'job_id':jid};aid=client.post('/api/saved',json=body).json()['id'];assert client.post('/api/saved',json=body).json()['id']==aid;assert client.patch(f'/api/applications/{aid}',json={'status':'Interview','event_start':'2027-01-05T10:00'}).status_code==200;assert len(client.get(f'/api/calendar/{cid}').json())==1;assert len(client.get(f'/api/applications/{aid}/history').json())==2

def test_portfolio(client):
    cid=new(client);r=client.post('/api/portfolio',json={'candidate_id':cid,'title':'Project','url':'https://example.com'});assert r.status_code==200;assert len(client.get(f'/api/portfolio/{cid}').json())==1;assert client.delete('/api/portfolio/'+str(r.json()['id'])).status_code==200;assert not client.get(f'/api/portfolio/{cid}').json()

def test_upload_missing_key(client,monkeypatch):
    monkeypatch.delenv('GROQ_API_KEY',raising=False);cid=new(client);r=client.post(f'/api/profiles/{cid}/resume',files={'file':('test.txt',b'Python SQL')});assert r.status_code==503

def test_unknown_candidate(client):assert client.get('/api/profiles/999').status_code==404

def test_resume_review_activation(client,monkeypatch,tmp_path):
    import backend.main as main
    import resume_parser
    monkeypatch.setattr(main,'ROOT',tmp_path)
    monkeypatch.setattr(resume_parser,'UPLOADS',tmp_path/'uploads')
    monkeypatch.setenv('GROQ_API_KEY','mock-test-key')
    # Mock provider only. Actual upload, parsing, metadata, review and SQLite are exercised.
    monkeypatch.setattr(main,'extract_profile',lambda text,key: {'full_name':'Test Student','email':'student@example.com','phone':'','location':'','summary':'Test profile','skills':['Python','SQL'],'education':[],'experience':[],'projects':[],'certifications':[]})
    cid=new(client);r=client.post(f'/api/profiles/{cid}/resume',files={'file':('test.txt',b'Skills: Python SQL')});assert r.status_code==200,r.text;v=r.json();assert client.get(f'/api/profiles/{cid}').json()['skills']==[]
    result=client.post(f'/api/profiles/{cid}/active-resume',json={'resume_id':v['resume_id'],'reviewed':v['extraction']});assert result.status_code==200,result.text;assert result.json()['skills']==['python','sql'];assert result.json()['active_resume']==v['resume_id'];assert client.get(f'/api/profiles/{cid}/resumes/{v["resume_id"]}/download').content==b'Skills: Python SQL'

def test_eligibility():
    j={**load_jobs()[0],'eligible_degrees':['B.Sc'],'minimum_experience_months':12};p={'skills':j['required_skills'],'education':[{'degree':'B.Tech'}]};r=compare(p,j);assert r['eligibility']=='conflict' and r['score']<=49

def test_preference_validation(client):
    cid=new(client); assert client.patch(f'/api/profiles/{cid}',json={'preferences':{'domains':'invalid'}}).status_code==422

def test_index_unavailable(client,monkeypatch,tmp_path):
    import backend.retrieval as retrieval
    import backend.main as main
    monkeypatch.setattr(retrieval,'INDEX',tmp_path/'absent');monkeypatch.setattr(main,'retriever',None)
    r=client.post('/api/search',json={'query':'Python','mode':'hybrid'});assert r.status_code==503 and 'index' in r.json()['detail'].lower()
