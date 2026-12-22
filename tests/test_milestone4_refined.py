import json
from test_milestone4 import client,candidate,post
from backend import milestone3
from backend.interview_practice import CATEGORIES,RUBRIC
from backend.jobs import load_jobs

def test_bookmark_toggle_preserves_progress(client):
    c=client; cid=candidate(c); jid=load_jobs()[0]['job_id']; req={'candidate_id':cid,'job_id':jid}
    aid=post(c,'saved',req)['id']; assert c.get(f'/api/saved/{cid}').json()[0]['bookmarked']==1
    assert c.delete(f'/api/saved/{aid}').status_code==200
    assert c.get(f'/api/applications/{cid}').json()==[]
    aid=post(c,'saved',req)['id']; assert c.patch(f'/api/applications/{aid}',json={'status':'Applied','notes':'Important note'}).status_code==200
    assert c.delete(f'/api/saved/{aid}').status_code==200
    assert c.get(f'/api/saved/{cid}').json()==[]
    record=c.get(f'/api/applications/{cid}').json()[0]; assert record['status']=='Applied' and record['notes']=='Important note' and not record['bookmarked']
    assert post(c,'saved',req)['id']==aid
    assert c.get(f'/api/saved/{cid}').json()[0]['bookmarked']==1

def test_bookmark_preserves_materials(client):
    c=client;cid=candidate(c);jid=load_jobs()[0]['job_id'];req={'candidate_id':cid,'job_id':jid}
    aid=post(c,'m4/materials',{**req,'resume':'Resume text','cover_letter':'Cover letter'})['id']
    assert c.delete(f'/api/saved/{aid}').status_code==200
    row=c.get(f'/api/applications/{cid}').json()[0];assert row['tailored_resume']=='Resume text' and not row['bookmarked']

def test_interview_round_and_validation(client,monkeypatch):
    c=client;cid=candidate(c);jid=load_jobs()[0]['job_id'];req={'candidate_id':cid,'job_id':jid,'consent':True}
    def fake(task,context):
        if 'exactly five' in task:return json.dumps({'questions':[{'category':cat,'question':f'Explain {cat}','guidance':'Give an example','model_answer':'Example concept'} for cat in CATEGORIES]})
        assert context['question']['question']==f"Explain {CATEGORIES[int(context['student_answer'][-1])]}"
        return json.dumps({'scores':{'accuracy':30,'relevance':20,'depth':15,'clarity':10},'strengths':'Relevant answer','improvements':'Add an example','model_answer':'Suggested concept'})
    monkeypatch.setattr(milestone3,'llm',fake)
    state=post(c,'m4/interview/start',req);sid=state['session_id'];assert len(state['questions'])==5 and 'model_answer' not in state['questions'][0]
    base={**req,'session_id':sid,'question_index':0,'message':'Answer 0'}
    assert c.post('/api/m4/interview/answer',json={**base,'message':'  '}).status_code==422
    assert c.post('/api/m4/interview/answer',json={**base,'question_index':1}).status_code==409
    other=candidate(c,'other@example.com');assert c.post('/api/m4/interview/answer',json={**base,'candidate_id':other}).status_code==404
    for i in range(5):
        state=post(c,'m4/interview/answer',{**base,'question_index':i,'message':f'Answer {i}'})
        assert state['answers'][i]['score']==75 and state['average']==75
    assert state['complete'] and c.get(f'/api/m4/interview/{cid}/{jid}').json()==state
    assert c.post('/api/m4/interview/answer',json=base).status_code==409

def test_invalid_ai_grade_does_not_record_score(client,monkeypatch):
    c=client;cid=candidate(c);jid=load_jobs()[0]['job_id'];req={'candidate_id':cid,'job_id':jid,'consent':True}
    monkeypatch.setattr(milestone3,'llm',lambda *args:json.dumps({'questions':[{'category':cat,'question':cat,'guidance':'hint','model_answer':'answer'} for cat in CATEGORIES]}))
    state=post(c,'m4/interview/start',req)
    monkeypatch.setattr(milestone3,'llm',lambda *args:json.dumps({'scores':{'accuracy':999,'relevance':25,'depth':20,'clarity':15}}))
    r=c.post('/api/m4/interview/answer',json={**req,'session_id':state['session_id'],'question_index':0,'message':'Answer'});assert r.status_code==502
    assert c.get(f'/api/m4/interview/{cid}/{jid}').json()['answers']==[]
