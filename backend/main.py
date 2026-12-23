from dotenv import load_dotenv
load_dotenv()
import os,json,hashlib,sqlite3,uuid
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI,HTTPException,UploadFile,File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field,field_validator
import database as db
from resume_parser import extract_text,store_file,MAX_BYTES
from llm_extractor import extract_profile,CandidateExtraction
from .jobs import ROOT,load_jobs,skills
from .retrieval import Retriever
from .scoring import compare,rank_matches
FIELDS=['skills','education','experience','projects','certifications']
STATUSES=['Saved','Planning to apply','Applied','Application under review','Shortlisted','Assessment','Interview','Interview completed','Offer','Rejected','Withdrawn']
TERMINAL={'Offer','Rejected','Withdrawn'}
def init():
 db.create_tables()
 with db.connect() as c:
  for name,typ in [('preferences',"TEXT DEFAULT '{}'"),('version','INTEGER DEFAULT 1'),('active_resume','INTEGER')]:
   if name not in [r['name'] for r in c.execute('pragma table_info(candidates)')]: c.execute(f'alter table candidates add column {name} {typ}')
  for name,typ in [('checksum','TEXT'),('extraction','TEXT')]:
   if name not in [r['name'] for r in c.execute('pragma table_info(resumes)')]: c.execute(f'alter table resumes add column {name} {typ}')
  c.executescript('''CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
  CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY,candidate_id INTEGER REFERENCES candidates(id),version INTEGER,dataset TEXT,result TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP);
  CREATE TABLE IF NOT EXISTS applications(id INTEGER PRIMARY KEY,candidate_id INTEGER REFERENCES candidates(id),job_id TEXT,status TEXT,notes TEXT DEFAULT '',resume_id INTEGER,updated TEXT DEFAULT CURRENT_TIMESTAMP,UNIQUE(candidate_id,job_id));
  CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY,application_id INTEGER REFERENCES applications(id) ON DELETE CASCADE,status TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP);
  CREATE TABLE IF NOT EXISTS swipes(id INTEGER PRIMARY KEY,candidate_id INTEGER REFERENCES candidates(id),job_id TEXT,action TEXT,created_application INTEGER,created TEXT DEFAULT CURRENT_TIMESTAMP);
  CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,candidate_id INTEGER REFERENCES candidates(id),title TEXT,start TEXT,end TEXT,kind TEXT,application_id INTEGER REFERENCES applications(id) ON DELETE SET NULL);
  CREATE TABLE IF NOT EXISTS portfolio(id INTEGER PRIMARY KEY,candidate_id INTEGER REFERENCES candidates(id),title TEXT,url TEXT,description TEXT);''')
  for name in ('application_date','deadline','interview_date','interview_outcome','follow_up','follow_up_notes','tailored_resume','cover_letter'):
   if name not in [r['name'] for r in c.execute('pragma table_info(applications)')]:c.execute(f"ALTER TABLE applications ADD COLUMN {name} TEXT DEFAULT ''")
  if 'bookmarked' not in [r['name'] for r in c.execute('pragma table_info(applications)')]:
   c.execute('ALTER TABLE applications ADD COLUMN bookmarked INTEGER NOT NULL DEFAULT 1')
   c.execute("UPDATE applications SET bookmarked=CASE WHEN status='Saved' THEN 1 ELSE 0 END")
  c.execute('CREATE TABLE IF NOT EXISTS interview_practice(id TEXT PRIMARY KEY,candidate_id INTEGER NOT NULL REFERENCES candidates(id),job_id TEXT NOT NULL,profile_version INTEGER NOT NULL,questions TEXT NOT NULL,answers TEXT NOT NULL)')
  c.execute('CREATE INDEX IF NOT EXISTS application_candidate_status ON applications(candidate_id,status)')
  c.execute('DELETE FROM jobs'); c.executemany('INSERT INTO jobs VALUES(?,?)',[(j['job_id'],json.dumps(j)) for j in load_jobs()])
  if os.getenv('AUTO_SEED_DEMO','').strip().lower() in ('1','true','yes') and not c.execute('SELECT 1 FROM candidates LIMIT 1').fetchone():
   c.execute("""INSERT INTO candidates(full_name,email,phone,location,summary,skills,education,experience,projects,certifications,preferences,version)
    VALUES(?,?,?,?,?,?,?,?,?,?,?,1)""",(
    'Aarav Mehta','aarav.mehta@demo.careerassistant.local','+91-90000-00000','Bengaluru, India',
    'Final-year CS student focused on Python, SQL, and applied machine learning internships.',
    json.dumps(['python','sql','pandas','scikit-learn','git','docker','react','javascript']),
    json.dumps([{'degree':'B.Tech Computer Science','institution':'Demo Institute of Technology','year':'2026','grade':'8.6/10'}]),
    json.dumps([{'role':'Data Science Intern','organization':'Campus Analytics Lab','duration':'3 months','description':'Built automated attendance reporting notebooks in Python and SQL.'}]),
    json.dumps([{'name':'Student Placement Predictor','technologies':['python','scikit-learn','pandas','sql'],'description':'Trained and evaluated classification baselines on anonymized cohort records.'}]),
    json.dumps(['Google Data Analytics Foundations']),
    json.dumps({'domains':['Data Analytics','Machine Learning','Software Development'],'roles':['Data Analyst Intern','ML Intern'],'locations':['Bengaluru','Remote'],'work_modes':['Remote','Hybrid']})
   ))
@asynccontextmanager
async def lifespan(app):
 init(); yield
app=FastAPI(title='CareerAssistant-AI',lifespan=lifespan)
_cors=[o.strip() for o in os.getenv('CORS_ORIGINS','http://localhost:5173,http://127.0.0.1:5173').split(',') if o.strip()]
app.add_middleware(CORSMiddleware,allow_origins=_cors,allow_methods=['GET','POST','PATCH','DELETE'],allow_headers=['Content-Type'])
def profile(cid):
 p=db.candidate(cid)
 if not p: raise HTTPException(404,'Candidate not found')
 for key in FIELDS+['preferences']: p[key]=json.loads(p[key] or ('{}' if key=='preferences' else '[]'))
 return p
def job(jid):
 with db.connect() as c: r=c.execute('SELECT payload FROM jobs WHERE id=?',(jid,)).fetchone()
 if not r: raise HTTPException(404,'Job not found')
 return json.loads(r[0])
def rows(q,args=()):
 with db.connect() as c:return [dict(r) for r in c.execute(q,args)]
class ProfileCreate(BaseModel):
 full_name:str=Field(min_length=1,max_length=150)
 email:str=Field(pattern=r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
 phone:str=''; location:str=''
 @field_validator('full_name')
 @classmethod
 def nonblank(cls,v):
  if not v.strip():raise ValueError('Name required')
  return v.strip()
class ProfileEdit(CandidateExtraction):
 preferences:dict=Field(default_factory=dict)
 @field_validator('preferences')
 @classmethod
 def validate_preferences(cls,v):
  for k in ('domains','roles','locations','work_modes'):
   if k in v and (not isinstance(v[k],list) or any(not isinstance(x,str) for x in v[k])):raise ValueError(k+' must be a list of strings')
  return v
class Search(BaseModel):
 query:str=Field(min_length=1,max_length=2000)
 filters:dict[str,str]=Field(default_factory=dict)
 mode:str='hybrid'; limit:int=Field(default=30,ge=1,le=180)
class Match(BaseModel):
 candidate_id:int; mode:str='hybrid'; explain_with_llm:bool=False
class Save(BaseModel):
 candidate_id:int; job_id:str
class Swipe(Save):
 action:str
class ApplicationEdit(BaseModel):
 status:str; notes:str|None=None; event_start:str|None=None
 application_date:str|None=None; deadline:str|None=None; interview_date:str|None=None; interview_outcome:str|None=None; follow_up:str|None=None; follow_up_notes:str|None=None
class Event(BaseModel):
 candidate_id:int; title:str=Field(min_length=1); start:str; end:str|None=None; kind:str='Reminder'
class Portfolio(BaseModel):
 candidate_id:int; title:str=Field(min_length=1); url:str=Field(pattern=r'^https?://[^\s]+$'); description:str=''
retriever=None
def get_retriever():
 global retriever
 if retriever is None: retriever=Retriever()
 return retriever
def search(q,filters,mode,limit):
 if mode not in ['keyword','semantic','hybrid']: raise HTTPException(422,'Invalid retrieval mode')
 try:return get_retriever().search(q,filters,mode,limit)
 except (RuntimeError,ImportError,OSError) as e:raise HTTPException(503,str(e))
@app.get('/api/health')
def health():return {'status':'ok','jobs':len(load_jobs()),'groq_configured':bool(os.getenv('GROQ_API_KEY')),'index_manifest_present':(ROOT/'storage/vector_index/manifest.json').exists(),'local_single_user':True}
@app.get('/api/profiles')
def profiles():return [profile(p['id']) for p in db.candidates()]
@app.post('/api/profiles',status_code=201)
def create(p:ProfileCreate):
 try: return profile(db.create_candidate(p.full_name,p.email,p.phone,p.location))
 except sqlite3.IntegrityError:raise HTTPException(409,'Email already exists')
@app.get('/api/profiles/{cid}')
def read(cid:int):return profile(cid)
@app.patch('/api/profiles/{cid}')
def edit(cid:int,p:ProfileEdit):
 old=profile(cid); data=p.model_dump(exclude_unset=True); data={k:v for k,v in data.items() if k in FIELDS+['full_name','email','phone','location','summary','preferences']}
 if not data:return old
 if 'full_name' in data and not data['full_name'].strip():raise HTTPException(422,'Name required')
 if 'email' in data:
  import re
  if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',data['email']):raise HTTPException(422,'Valid email required')
 if 'skills' in data:data['skills']=skills(data['skills'])
 try:
  with db.connect() as c:c.execute('UPDATE candidates SET '+','.join(k+'=?' for k in data)+',version=version+1 WHERE id=?',[*[json.dumps(v) if isinstance(v,(list,dict)) else v for v in data.values()],cid])
 except sqlite3.IntegrityError:raise HTTPException(409,'Email already exists')
 return profile(cid)
@app.post('/api/profiles/{cid}/resume')
async def upload(cid:int,file:UploadFile=File(...)):
 profile(cid); content=await file.read(MAX_BYTES+1)
 try:text=extract_text(file.filename,content)
 except Exception as e:raise HTTPException(422,f'Resume cannot be read: {type(e).__name__}: {e}')
 key=os.getenv('GROQ_API_KEY','')
 if not key:raise HTTPException(503,'Set GROQ_API_KEY in local .env before extraction')
 from starlette.concurrency import run_in_threadpool
 try:result=await run_in_threadpool(extract_profile,text,key)
 except Exception:raise HTTPException(502,'Groq extraction failed; verify API key, model and connectivity')
 result['skills']=skills(result['skills']); meta=store_file(file.filename,content); digest=hashlib.sha256(content).hexdigest()
 try:
  with db.connect() as c:
   rid=c.execute('INSERT INTO resumes(candidate_id,filename,file_type,file_size,stored_path,checksum,extraction) VALUES(?,?,?,?,?,?,?)',(cid,meta['filename'],meta['file_type'],meta['file_size'],meta['stored_path'],digest,json.dumps(result))).lastrowid
 except Exception:
  (ROOT/meta['stored_path']).unlink(missing_ok=True); raise
 return {'resume_id':rid,'extraction':result,'review_required':True}
@app.get('/api/profiles/{cid}/resumes')
def resumes(cid:int):
 profile(cid); return rows('SELECT id,filename,file_type,file_size,uploaded_at,checksum,extraction FROM resumes WHERE candidate_id=? ORDER BY id DESC',(cid,))
@app.get('/api/profiles/{cid}/resumes/{rid}/download')
def download(cid:int,rid:int):
 profile(cid); r=rows('SELECT * FROM resumes WHERE id=? AND candidate_id=?',(rid,cid))
 if not r:raise HTTPException(404,'Resume not found')
 path=(ROOT/r[0]['stored_path']).resolve()
 if not path.is_relative_to((ROOT/'uploads').resolve()) or not path.is_file():raise HTTPException(404,'Resume file unavailable')
 return FileResponse(path,filename=r[0]['filename'])
class Activate(BaseModel):
 resume_id:int; reviewed:ProfileEdit
@app.post('/api/profiles/{cid}/active-resume')
def activate(cid:int,a:Activate):
 old=profile(cid); data=a.reviewed.model_dump(exclude_unset=True); data={k:v for k,v in data.items() if k in FIELDS+['summary','phone','location','full_name','email']}
 for k in ('full_name','email'):
  if k in data and not data[k].strip():data.pop(k)
 if 'email' in data:
  import re
  if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',data['email']):raise HTTPException(422,'Valid email required')
 if not data:raise HTTPException(422,'Review extracted data first')
 if 'skills' in data:data['skills']=skills(data['skills'])
 with db.connect() as c:
  if not c.execute('SELECT 1 FROM resumes WHERE id=? AND candidate_id=?',(a.resume_id,cid)).fetchone():raise HTTPException(404,'Resume not found')
  try:c.execute('UPDATE candidates SET '+','.join(k+'=?' for k in data)+',active_resume=?,version=version+1 WHERE id=?',[*[json.dumps(v) if isinstance(v,list) else v for v in data.values()],a.resume_id,cid])
  except sqlite3.IntegrityError:raise HTTPException(409,'Email already exists')
 return profile(cid)
@app.get('/api/jobs')
def jobs():return load_jobs()
@app.get('/api/jobs/map')
def map_jobs():return [j for j in load_jobs() if j['latitude'] is not None and j['longitude'] is not None]
@app.get('/api/jobs/{jid}')
def read_job(jid:str):return job(jid)
@app.post('/api/search')
def find(s:Search):return search(s.query,s.filters,s.mode,s.limit)
@app.post('/api/matching')
def matching(m:Match):
 p=profile(m.candidate_id)
 q=' '.join(p['skills']+[str(x) for x in p['education']+p['projects']+p['experience']]+p['preferences'].get('domains',[]))
 if not q.strip():raise HTTPException(422,'Add skills, projects or education first')
 retrieved=search(q,{},m.mode,60); result=[]
 for r in retrieved:
  v=compare(p,r['job']); v['retrieval']={k:r[k] for k in ['hybrid_score','semantic_score','lexical_score','chunks']}; result.append(v)
 result=rank_matches(result)
 for i,r in enumerate(result,1):r['rank']=i
 explanation_status='deterministic only'
 if m.explain_with_llm and result:
  from .explanation import enrich
  explanation_status=enrich(result)
 sid=uuid.uuid4().hex
 with db.connect() as c:c.execute('INSERT INTO sessions(id,candidate_id,version,dataset,result) VALUES(?,?,?,?,?)',(sid,p['id'],p['version'],get_retriever().signature,json.dumps(result)))
 return {'session_id':sid,'profile_version':p['version'],'mode':m.mode,'explanation_status':explanation_status,'results':result}
@app.get('/api/matching/{sid}')
def session(sid:str):
 r=rows('SELECT * FROM sessions WHERE id=?',(sid,))
 if not r:raise HTTPException(404,'Session not found')
 s=r[0];return {**s,'stale':profile(s['candidate_id'])['version']!=s['version'] or get_retriever().signature!=s['dataset'],'result':json.loads(s['result'])}
def save_in(c,cid,jid):
 old=c.execute('SELECT id FROM applications WHERE candidate_id=? AND job_id=?',(cid,jid)).fetchone()
 if old:
  c.execute("UPDATE applications SET bookmarked=1 WHERE id=?",(old[0],))
  return old[0],False
 aid=c.execute('INSERT INTO applications(candidate_id,job_id,status,resume_id,deadline) VALUES(?,?,?,?,?)',(cid,jid,'Saved',profile(cid)['active_resume'],job(jid).get('application_deadline') or '')).lastrowid
 c.execute('INSERT INTO history(application_id,status) VALUES(?,?)',(aid,'Saved'));return aid,True
@app.post('/api/saved')
def save(s:Save):
 profile(s.candidate_id);job(s.job_id)
 with db.connect() as c:aid,_=save_in(c,s.candidate_id,s.job_id)
 return {'id':aid}
@app.get('/api/applications/{cid}')
def applications(cid:int):
 profile(cid); data=rows('SELECT * FROM applications WHERE candidate_id=? ORDER BY updated DESC',(cid,))
 for a in data:
  try:a['job']=job(a['job_id'])
  except HTTPException:a['job']=None
 return data
@app.get('/api/saved/{cid}')
def saved(cid:int):return [a for a in applications(cid) if a['bookmarked']]
def remove_bookmark(c,aid):
 row=c.execute('SELECT * FROM applications WHERE id=?',(aid,)).fetchone()
 if not row or not row['bookmarked']:raise HTTPException(404,'Saved record not found')
 # Never erase progressed applications, notes, materials or manually added dates.
 tracked=any(row[k] for k in ('notes','application_date','interview_date','interview_outcome','follow_up','follow_up_notes','tailored_resume','cover_letter')) or row['deadline']!=(job(row['job_id']).get('application_deadline') or '')
 if row['status']=='Saved' and not tracked:
  c.execute('DELETE FROM applications WHERE id=?',(aid,))
 else:c.execute('UPDATE applications SET bookmarked=0 WHERE id=?',(aid,))
@app.delete('/api/saved/{aid}')
def unsave(aid:int):
 with db.connect() as c:remove_bookmark(c,aid)
 return {'deleted':True}
@app.patch('/api/applications/{aid}')
def update_application(aid:int,a:ApplicationEdit):
 if a.status not in STATUSES:raise HTTPException(422,'Invalid status')
 with db.connect() as c:
  r=c.execute('SELECT * FROM applications WHERE id=?',(aid,)).fetchone()
  if not r:raise HTTPException(404,'Application not found')
  from datetime import datetime,date
  changes=a.model_dump(exclude_none=True,exclude={'event_start'})
  if a.event_start:changes['interview_date']=a.event_start
  for k in ('application_date','deadline','interview_date','follow_up'):
   if changes.get(k):
    try:
     if k in ('application_date','deadline'):date.fromisoformat(changes[k])
     else:datetime.fromisoformat(changes[k])
    except ValueError:raise HTTPException(422,'Invalid date: '+k)
  if a.status=='Applied' and not r['application_date'] and not changes.get('application_date'):changes['application_date']=date.today().isoformat()
  c.execute('UPDATE applications SET '+','.join(k+'=?' for k in changes)+',updated=CURRENT_TIMESTAMP WHERE id=?',[*changes.values(),aid])
  if r['status']!=a.status:c.execute('INSERT INTO history(application_id,status) VALUES(?,?)',(aid,a.status))
  for field,kind in [('deadline','Application deadline'),('interview_date','Interview'),('follow_up','Follow-up')]:
   if field not in changes and a.status not in TERMINAL:continue
   c.execute('DELETE FROM events WHERE application_id=? AND kind=?',(aid,kind))
   if changes.get(field) and a.status not in TERMINAL:c.execute('INSERT INTO events(candidate_id,title,start,kind,application_id) VALUES(?,?,?,?,?)',(r['candidate_id'],kind+' — '+job(r['job_id'])['job_title'],changes[field],kind,aid))
 return {'updated':True}
@app.get('/api/applications/{aid}/history')
def history(aid:int):return rows('SELECT * FROM history WHERE application_id=? ORDER BY id',(aid,))
@app.post('/api/discovery/swipe')
def swipe(s:Swipe):
 profile(s.candidate_id);job(s.job_id)
 if s.action not in ['save','skip']:raise HTTPException(422,'Invalid action')
 with db.connect() as c:
  created=False
  if s.action=='save':_,created=save_in(c,s.candidate_id,s.job_id)
  c.execute('INSERT INTO swipes(candidate_id,job_id,action,created_application) VALUES(?,?,?,?)',(s.candidate_id,s.job_id,s.action,int(created)))
 return {'action':s.action}
@app.post('/api/discovery/{cid}/undo')
def undo(cid:int):
 profile(cid)
 with db.connect() as c:
  r=c.execute('SELECT * FROM swipes WHERE candidate_id=? ORDER BY id DESC LIMIT 1',(cid,)).fetchone()
  if not r:raise HTTPException(404,'No swipe to undo')
  if r['created_application']:
   a=c.execute('SELECT id,bookmarked FROM applications WHERE candidate_id=? AND job_id=?',(cid,r['job_id'])).fetchone()
   if a and a['bookmarked']:remove_bookmark(c,a['id'])
  c.execute('DELETE FROM swipes WHERE id=?',(r['id'],))
 return {'job_id':r['job_id']}
@app.get('/api/discovery/{cid}')
def discovery(cid:int):
 profile(cid); return rows('SELECT * FROM swipes WHERE candidate_id=? ORDER BY id',(cid,))
def validate_event(e):
 from datetime import datetime
 try:
  start=datetime.fromisoformat(e.start)
  if e.end and datetime.fromisoformat(e.end)<start:raise ValueError()
 except (ValueError,TypeError):raise HTTPException(422,'Invalid event dates')
@app.get('/api/calendar/{cid}')
def calendar(cid:int):profile(cid);return rows('SELECT * FROM events WHERE candidate_id=? ORDER BY start',(cid,))
@app.post('/api/calendar/events')
def add_event(e:Event):
 profile(e.candidate_id);validate_event(e)
 with db.connect() as c:rid=c.execute('INSERT INTO events(candidate_id,title,start,end,kind) VALUES(?,?,?,?,?)',(e.candidate_id,e.title,e.start,e.end,e.kind)).lastrowid
 return {'id':rid}
@app.patch('/api/calendar/events/{eid}')
def edit_event(eid:int,e:Event):
 validate_event(e)
 with db.connect() as c:
  if not c.execute('UPDATE events SET title=?,start=?,end=?,kind=? WHERE id=? AND candidate_id=?',(e.title,e.start,e.end,e.kind,eid,e.candidate_id)).rowcount:raise HTTPException(404,'Event not found')
 return {'updated':True}
@app.delete('/api/calendar/events/{eid}')
def delete_event(eid:int):
 with db.connect() as c:c.execute('DELETE FROM events WHERE id=?',(eid,))
 return {'deleted':True}
@app.get('/api/portfolio/{cid}')
def portfolio(cid:int):profile(cid);return rows('SELECT * FROM portfolio WHERE candidate_id=?',(cid,))
@app.post('/api/portfolio')
def add_portfolio(p:Portfolio):
 profile(p.candidate_id)
 with db.connect() as c:rid=c.execute('INSERT INTO portfolio(candidate_id,title,url,description) VALUES(?,?,?,?)',(p.candidate_id,p.title,p.url,p.description)).lastrowid
 return {'id':rid}
@app.patch('/api/portfolio/{pid}')
def edit_portfolio(pid:int,p:Portfolio):
 with db.connect() as c:
  if not c.execute('UPDATE portfolio SET title=?,url=?,description=? WHERE id=? AND candidate_id=?',(p.title,p.url,p.description,pid,p.candidate_id)).rowcount:raise HTTPException(404,'Portfolio item not found')
 return {'updated':True}
@app.delete('/api/portfolio/{pid}')
def delete_portfolio(pid:int):
 with db.connect() as c:c.execute('DELETE FROM portfolio WHERE id=?',(pid,))
 return {'deleted':True}
@app.get('/api/dashboard/{cid}')
def dashboard(cid:int):
 p=profile(cid); apps=applications(cid); sessions=rows('SELECT id,version,dataset,result,created FROM sessions WHERE candidate_id=? ORDER BY rowid DESC LIMIT 1',(cid,)); latest=sessions[0] if sessions else None
 if latest and (latest['version']!=p['version'] or latest['dataset']!=get_retriever().signature):latest=None
 return {'profile':p,'completion':round(100*sum(bool(p[k]) for k in ['full_name','email','skills','education','projects','preferences'])/6),'saved':sum(bool(a['bookmarked']) for a in apps),'active':sum(a['status'] not in TERMINAL|{'Saved'} for a in apps),'matches':json.loads(latest['result']) if latest else [],'events':calendar(cid),'applications':apps}

# Milestone 3 endpoints (local single-user workspace)
from . import milestone3 as m3
class CareerRequest(BaseModel):
 candidate_id:int
 job_id:str|None=None
 message:str=Field(default='',max_length=6000)
 conversation_id:str=Field(default='default',max_length=80)
 job_ids:list[str]=Field(default_factory=list,max_length=5)
 intent:str='guidance'
 consent:bool=False

def m3_context(a):
 p=profile(a.candidate_id)
 if not a.job_id:raise HTTPException(422,'Select a role first')
 return p,job(a.job_id)
def ai_call(a,fn):
 if not a.consent:raise HTTPException(422,'Consent to send profile context to Groq is required')
 try:return fn()
 except (RuntimeError,ValueError,KeyError,IndexError,m3.requests.RequestException) as e:raise HTTPException(502,str(e))
@app.post('/api/m3/gaps')
def m3_gaps(a:CareerRequest):return m3.gap_analysis(*m3_context(a))
@app.post('/api/m3/materials')
def m3_materials(a:CareerRequest):return ai_call(a,lambda:m3.materials(*m3_context(a)))
@app.post('/api/m3/interview')
def m3_interview(a:CareerRequest):return {'text':ai_call(a,lambda:m3.interview(*m3_context(a)))}
@app.post('/api/m3/mock')
def m3_mock(a:CareerRequest):
 p,j=m3_context(a)
 return {'text':ai_call(a,lambda:m3.llm('Conduct mock interview practice. If an answer is supplied, evaluate it constructively and give a model answer and next question. Otherwise ask one question.',{'profile':m3.safe_profile(p),'job':j,'practice':a.message}))}
@app.post('/api/m3/assistant')
def m3_assistant(a:CareerRequest):
 p=profile(a.candidate_id)
 if not a.message.strip():raise HTTPException(422,'Enter a question')
 if not a.consent:raise HTTPException(422,'Consent required')
 with db.connect() as c:
  c.execute('CREATE TABLE IF NOT EXISTS career_chat(id INTEGER PRIMARY KEY,candidate_id INTEGER,conversation_id TEXT,role TEXT,content TEXT)')
  history=[dict(r) for r in c.execute('SELECT role,content FROM career_chat WHERE candidate_id=? AND conversation_id=? ORDER BY id DESC LIMIT 12',(a.candidate_id,a.conversation_id))][::-1]
 try: retrieved=search(a.message+' '+ ' '.join(p['skills']),{},'hybrid',6); retrieval_mode='hybrid'
 except HTTPException:retrieved=search(a.message+' '+ ' '.join(p['skills']),{},'keyword',6); retrieval_mode='keyword fallback'
 selected=[job(i) for i in dict.fromkeys(([a.job_id] if a.job_id else [])+a.job_ids)]
 candidates={r['job']['job_id']:r['job'] for r in retrieved}
 candidates.update({j['job_id']:j for j in selected})
 evidence=[{'job':j,'match':{k:v for k,v in compare(p,j).items() if k!='job'},'gaps':m3.gap_analysis(p,j)['gaps']} for j in candidates.values()]
 agent_output=None
 if a.intent=='materials':
  agent_output=ai_call(a,lambda:m3.materials(*m3_context(a)))
 elif a.intent=='interview':
  agent_output=ai_call(a,lambda:m3.interview(*m3_context(a)))
 elif a.intent not in ('guidance','gaps'):raise HTTPException(422,'Invalid assistant intent')
 elif a.intent=='gaps':agent_output=m3.gap_analysis(*m3_context(a))
 result=ai_call(a,lambda:m3.llm('Answer the student question using retrieved role evidence, matching scores and gaps. Compare roles when asked. Provide application customization and interview guidance where relevant. Refer to exact role/company names; distinguish practice records from verified vacancies. Use conversation history to resolve references.',{'profile':m3.safe_profile(p),'history':history,'question':a.message,'roles':evidence,'retrieval_mode':retrieval_mode,'agent_output':agent_output}))
 with db.connect() as c:c.executemany('INSERT INTO career_chat(candidate_id,conversation_id,role,content) VALUES(?,?,?,?)',[(a.candidate_id,a.conversation_id,'user',a.message),(a.candidate_id,a.conversation_id,'assistant',result)])
 return {'text':result,'agent_output':agent_output,'retrieval_mode':retrieval_mode,'sources':[{'job_id':j['job_id'],'title':j['job_title'],'company':j['company'],'source_type':j['source_type']} for j in candidates.values()]}

class MaterialsSave(Save):
 resume:str=Field(max_length=40000)
 cover_letter:str=Field(max_length=40000)
@app.post('/api/m4/materials')
def attach_materials(a:MaterialsSave):
 profile(a.candidate_id);job(a.job_id)
 with db.connect() as c:
  aid,_=save_in(c,a.candidate_id,a.job_id)
  c.execute('UPDATE applications SET tailored_resume=?,cover_letter=?,updated=CURRENT_TIMESTAMP WHERE id=?',(a.resume,a.cover_letter,aid))
 return {'id':aid}

from . import interview_practice as practice
class PracticeAnswer(CareerRequest):
 session_id:str=Field(min_length=1,max_length=80)
 question_index:int=Field(ge=0,lt=5)

def practice_state(row):
 qs=json.loads(row['questions']); answers=json.loads(row['answers'])
 return {'session_id':row['id'],'job_id':row['job_id'],'questions':[{'category':q['category'],'question':q['question'],'guidance':q['guidance']} for q in qs], 'answers':answers,'average':round(sum(a['score'] for a in answers)/len(answers),1) if answers else None,'complete':len(answers)==len(qs)}
@app.post('/api/m4/interview/start')
def start_practice(a:CareerRequest):
 p,j=m3_context(a); qs=ai_call(a,lambda:practice.questions(p,j)); sid=uuid.uuid4().hex
 with db.connect() as c:c.execute('INSERT INTO interview_practice VALUES(?,?,?,?,?,?)',(sid,a.candidate_id,a.job_id,p['version'],json.dumps(qs),'[]'))
 return practice_state(rows('SELECT * FROM interview_practice WHERE id=?',(sid,))[0])
@app.post('/api/m4/interview/answer')
def answer_practice(a:PracticeAnswer):
 p,j=m3_context(a)
 if not a.message.strip():raise HTTPException(422,'Enter your answer first')
 found=rows('SELECT * FROM interview_practice WHERE id=? AND candidate_id=? AND job_id=?',(a.session_id,a.candidate_id,a.job_id))
 if not found:raise HTTPException(404,'Interview session not found')
 row=found[0]; answers=json.loads(row['answers']); qs=json.loads(row['questions'])
 if row['profile_version']!=p['version']:raise HTTPException(409,'Profile changed. Start a new interview.')
 if a.question_index!=len(answers):raise HTTPException(409,'Answer the current question only.')
 feedback=ai_call(a,lambda:practice.grade(p,j,qs[a.question_index],a.message.strip()))
 answers.append({'question_index':a.question_index,'answer':a.message.strip(),**feedback})
 with db.connect() as c:
  if not c.execute('UPDATE interview_practice SET answers=? WHERE id=? AND answers=?',(json.dumps(answers),row['id'],row['answers'])).rowcount:raise HTTPException(409,'Answer already submitted.')
 return practice_state({**row,'answers':json.dumps(answers)})
@app.get('/api/m4/interview/{cid}/{jid}')
def latest_practice(cid:int,jid:str):
 p=profile(cid);job(jid)
 found=rows('SELECT * FROM interview_practice WHERE candidate_id=? AND job_id=? AND profile_version=? ORDER BY rowid DESC LIMIT 1',(cid,jid,p['version']))
 return practice_state(found[0]) if found else None

_DIST=ROOT/'frontend/dist'
if (_DIST/'assets').is_dir():
 app.mount('/assets',StaticFiles(directory=_DIST/'assets'),name='assets')
@app.get('/{full_path:path}')
def serve_spa(full_path:str):
 if full_path.startswith('api/') or full_path=='api':
  raise HTTPException(404,'Not found')
 candidate_file=(_DIST/full_path).resolve()
 if full_path and candidate_file.is_relative_to(_DIST.resolve()) and candidate_file.is_file():
  return FileResponse(candidate_file)
 index_file=_DIST/'index.html'
 if index_file.is_file():
  return FileResponse(index_file)
 raise HTTPException(404,'Frontend build not found. Run npm run build in frontend/.')
