"""Validated job records and conservative skill normalization."""
import re, json, hashlib, csv
from difflib import SequenceMatcher
from urllib.parse import urlsplit
from pathlib import Path
from pydantic import BaseModel, Field, field_validator, model_validator
ROOT=Path(__file__).resolve().parents[1]
ALIASES={'js':'JavaScript','react.js':'React','reactjs':'React','postgres':'PostgreSQL','ml':'Machine Learning','nlp':'Natural Language Processing','sklearn':'scikit-learn','nodejs':'Node.js','ts':'TypeScript','powerbi':'Power BI'}
def norm(s):
    s=' '.join(s.strip().split()); return ALIASES.get(s.casefold(),s).casefold()
def skills(items): return sorted({norm(s) for s in items if isinstance(s,str) and s.strip()})
class Job(BaseModel):
    job_id:str=''
    job_title:str=Field(min_length=1)
    company:str=Field(min_length=1)
    domain:str
    job_description:str=Field(min_length=20)
    department:str|None=None
    location:str|None=None
    work_mode:str|None=None
    employment_type:str='Internship'
    responsibilities:list[str]=Field(default_factory=list)
    required_skills:list[str]=Field(default_factory=list)
    preferred_skills:list[str]=Field(default_factory=list)
    qualifications:list[str]=Field(default_factory=list)
    minimum_experience_months:int|None=Field(default=None,ge=0)
    experience_requirements:str|None=None
    education_requirements:str|None=None
    eligible_degrees:list[str]=Field(default_factory=list)
    stipend_min:float|None=None
    stipend_max:float|None=None
    currency:str|None=None
    compensation_period:str|None=None
    internship_duration:str|None=None
    application_deadline:str|None=None
    start_date:str|None=None
    end_date:str|None=None
    office_address:str|None=None
    latitude:float|None=Field(default=None,ge=-90,le=90)
    longitude:float|None=Field(default=None,ge=-180,le=180)
    location_precision:str|None=None
    source_url:str|None=None
    source_type:str='synthetic'
    collection_date:str|None=None
    posting_status:str='not_a_vacancy'
    application_url:str|None=None
    source_verification_status:str='synthetic'
    @field_validator('source_url','application_url')
    @classmethod
    def safe_url(cls,v):
        if v is None: return None
        u=urlsplit(v)
        if u.scheme not in ('https','http') or not u.netloc or u.username or u.password: raise ValueError('Expected public HTTP(S) URL')
        return v
    @field_validator('work_mode',mode='before')
    @classmethod
    def standard_mode(cls,v):
        if v is None: return None
        return {'remote':'Remote','hybrid':'Hybrid','on-site':'On-site','onsite':'On-site','in_person':'On-site','in-person':'On-site'}.get(str(v).strip().casefold())
    @model_validator(mode='after')
    def source_safety(self):
        if self.source_type in ('synthetic','representative'):
            self.application_url=None
            self.posting_status='not_a_vacancy'
        if (self.latitude is None)!=(self.longitude is None): raise ValueError('Coordinates must be supplied as a pair')
        return self
    @field_validator('required_skills','preferred_skills')
    @classmethod
    def normalize(cls,v): return skills(v)
def clean(records):
    out=[]; rejected=[]; seen=set(); duplicates=0; near_duplicates=0; groups={}
    for i,raw in enumerate(records):
        try:
            j=Job.model_validate(raw); j.company=' '.join(j.company.split()); j.job_title=' '.join(j.job_title.split())
            key='|'.join([j.company.casefold(),j.job_title.casefold(),(j.location or '').casefold(),(j.work_mode or '').casefold()]);
            if key in seen: duplicates+=1; continue
            group=(j.company.casefold(),(j.location or '').casefold(),(j.work_mode or '').casefold())
            near=any(SequenceMatcher(None,j.job_title.casefold(),old.job_title.casefold()).ratio()>=.94 and SequenceMatcher(None,j.job_description[:3000].casefold(),old.job_description[:3000].casefold()).ratio()>=.96 for old in groups.get(group,[]))
            if near: near_duplicates+=1; continue
            groups.setdefault(group,[]).append(j)
            j.job_id=hashlib.sha256(key.encode()).hexdigest()[:20]; seen.add(key); out.append(j.model_dump())
        except Exception as e: rejected.append({'row':i,'reason':str(e)})
    return out,{'input':len(records),'valid':len(out),'duplicates':duplicates,'near_duplicates':near_duplicates,'rejected':rejected,'provenance':{s:sum(j['source_type']==s for j in out) for s in sorted({j['source_type'] for j in out})}}
def load_jobs(): return json.loads((ROOT/'data/processed/jobs_cleaned.json').read_text(encoding='utf-8'))
