from .jobs import skills,norm
WEIGHTS={'required':40,'preferred':10,'education':15,'experience':15,'projects':15,'interest':5}
def compare(profile,job):
    known=set(skills(profile.get('skills',[]))) | {s for p in profile.get('projects',[]) for s in skills(p.get('technologies',[]))}
    required=set(skills(job['required_skills'])); preferred=set(skills(job['preferred_skills']))
    hit=known & required; wanted=known & preferred
    components={'required':len(hit)/len(required) if required else None,'preferred':len(wanted)/len(preferred) if preferred else None}
    degrees=[norm(x.get('degree','')) for x in profile.get('education',[]) if isinstance(x,dict)]
    eligible=job.get('eligible_degrees',[])
    education=any(norm(d)==norm(c) for d in eligible for c in degrees)
    conflict=bool(eligible and degrees and not education)
    components['education']=float(education) if eligible else None
    minimum=job.get('minimum_experience_months'); months=profile.get('verified_relevant_experience_months',{}).get(job['domain']); months=months if isinstance(months,(int,float)) and not isinstance(months,bool) and months>=0 else None
    components['experience']=None if minimum in (None,0) else min(1,months/minimum) if isinstance(months,(int,float)) and months>=0 else 0
    relevant=[]
    for p in profile.get('projects',[]):
        overlap=set(skills(p.get('technologies',[]))) & required
        if overlap: relevant.append({'name':p.get('name',''),'matched_skills':sorted(overlap)})
    project_skills={s for p in relevant for s in p['matched_skills']}
    components['projects']=len(project_skills)/len(required) if required else None
    interests=skills(profile.get('preferences',{}).get('domains',[]))
    components['interest']=float(norm(job['domain']) in interests) if interests else None
    total=sum(WEIGHTS[k] for k,v in components.items() if v is not None)
    score=round(100*sum(WEIGHTS[k]*v for k,v in components.items() if v is not None)/total,1) if total else 0
    eligibility='conflict' if conflict else 'unknown' if (eligible and not degrees) or (minimum and months is None) or (minimum is None and not eligible) else 'review' if minimum and months<minimum else 'no explicit conflict'
    if eligibility in ('conflict','review'): score=min(score,49)
    return {'job':job,'score':score,'components':{k:None if v is None else round(v*100,1) for k,v in components.items()},'matched_required':sorted(hit),'missing_required':sorted(required-known),'matched_preferred':sorted(wanted),'missing_preferred':sorted(preferred-known),'relevant_projects':relevant,'eligibility':eligibility,'label':'Insufficient requirements' if not required else 'Strong match' if score>=75 else 'Moderate match' if score>=50 else 'Low match','explanation':f'{len(hit)} of {len(required)} stated required skills matched. {len(wanted)} of {len(preferred)} preferred skills matched. Eligibility: {eligibility}. Unspecified requirements are excluded; unknown applicable experience or education receives no credit. This score is not a hiring probability.'}


def rank_matches(matches):
    """Rank by retrieval relevance plus profile compatibility; retain score as fit, not rank."""
    for i,match in enumerate(matches):
        match['ranking_score']=round(90/(1+i/10)+0.1*match['score'],6)
    return sorted(matches,key=lambda x:(x['eligibility'] not in ('conflict','review'),x['ranking_score']),reverse=True)
