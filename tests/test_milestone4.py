import json
import pytest
from fastapi.testclient import TestClient
import database
from backend import main, milestone3
from backend.jobs import load_jobs
from backend.retrieval import Retriever
from backend.scoring import compare

@pytest.fixture
def client(tmp_path,monkeypatch):
    import resume_parser
    monkeypatch.setattr(database,'DB',tmp_path/'test.db')
    monkeypatch.setattr(resume_parser,'UPLOADS',tmp_path/'uploads')
    monkeypatch.setattr(main,'ROOT',tmp_path)
    monkeypatch.setenv('GROQ_API_KEY','mock-only')
    monkeypatch.setattr(main,'retriever',Retriever())
    with TestClient(main.app) as c:yield c

def post(c,path,data):
    r=c.post('/api/'+path,json=data); assert r.status_code in (200,201),r.text;return r.json()

def candidate(c,email='test@example.com'):
    return post(c,'profiles',{'full_name':'Test Student','email':email})['id']

def test_complete_workflow(client,monkeypatch):
    c=client;cid=candidate(c);j=load_jobs()[0];jid=j['job_id'];skill=j['required_skills'][0]
    extraction={'skills':[skill],'projects':[{'name':'Evidence project','technologies':[skill]}]}
    monkeypatch.setattr(main,'extract_profile',lambda text,key: extraction)
    r=c.post(f'/api/profiles/{cid}/resume',files={'file':('sample.txt',f'Skill: {skill}'.encode())});assert r.status_code==200,r.text
    post(c,f'profiles/{cid}/active-resume',{'resume_id':r.json()['resume_id'],'reviewed':extraction})
    assert post(c,'search',{'query':skill,'mode':'keyword'})
    ranked=post(c,'matching',{'candidate_id':cid,'mode':'keyword'});assert ranked['results']
    req={'candidate_id':cid,'job_id':jid,'consent':True}
    gap=post(c,'m3/gaps',req);assert gap['match']['job']['job_id']==jid
    calls=[]
    def fake(task,context):
        calls.append(context)
        if 'ONLY JSON' in task:return json.dumps({'skills':[0,999],'projects':[0],'invented':'fake award'})
        return 'Evidence-based practice guidance'
    monkeypatch.setattr(milestone3,'llm',fake)
    mat=post(c,'m3/materials',req);assert skill in mat['resume'] and 'fake award' not in mat['resume']
    assert post(c,'m3/interview',req)['text'];assert calls[-1]['job']['job_id']==jid
    assert post(c,'m3/mock',{**req,'message':'My answer'})['text']
    post(c,'m3/assistant',{**req,'message':'Compare my fit','conversation_id':'test'})
    post(c,'m3/assistant',{**req,'message':'What should I learn next?','conversation_id':'test'})
    assert len(calls[-1]['history'])==2 and calls[-1]['history'][0]['content']=='Compare my fit'
    a=post(c,'m4/materials',{**req,'resume':mat['resume'],'cover_letter':mat['cover_letter']})['id']
    assert c.patch(f'/api/applications/{a}',json={'status':'Interview','deadline':'2027-01-15','interview_date':'2027-01-10T10:00','follow_up':'2027-01-11T12:00','notes':'Prepare'}).status_code==200
    record=c.get(f'/api/applications/{cid}').json()[0];assert record['tailored_resume']==mat['resume'];assert record['notes']=='Prepare';assert len(c.get(f'/api/calendar/{cid}').json())==3
    assert c.patch(f'/api/applications/{a}',json={'status':'Offer'}).status_code==200
    assert c.get(f'/api/calendar/{cid}').json()==[];assert len(c.get(f'/api/applications/{a}/history').json())==3

def test_tracker_validation_and_isolation(client):
    c=client;cid=candidate(c);other=candidate(c,'other@example.com');jid=load_jobs()[0]['job_id'];aid=post(c,'saved',{'candidate_id':cid,'job_id':jid})['id']
    assert c.patch(f'/api/applications/{aid}',json={'status':'Applied','deadline':'invalid'}).status_code==422
    assert c.get(f'/api/applications/{cid}').json()[0]['status']=='Saved'
    assert c.get(f'/api/applications/{other}').json()==[]
    assert c.patch(f'/api/applications/{aid}',json={'status':'Applied','notes':'keep'}).status_code==200
    assert c.patch(f'/api/applications/{aid}',json={'status':'Shortlisted'}).status_code==200
    row=c.get(f'/api/applications/{cid}').json()[0];assert row['notes']=='keep' and row['application_date']

def test_project_evidence_and_alias():
    j={**load_jobs()[0],'required_skills':['JavaScript'],'preferred_skills':[]};p={'skills':[],'projects':[{'technologies':['JS']}]}
    assert compare(p,j)['matched_required']==['javascript']
    assert not any(g['category']=='Critical / missing skill' for g in milestone3.gap_analysis(p,j)['gaps'])

def test_irrelevant_keyword():
    assert Retriever().search('zzzxxyyqqq',mode='keyword')==[]
