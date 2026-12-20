from sqlalchemy import select,update
from .queue import Job
from itertools import islice

def redact(queue,*,before,limit=100,confirmed=False,names=None):
    if type(before) is not int or not 0<=before<2**63 or type(limit) is not int or not 1<=limit<=1000 or type(confirmed) is not bool:raise ValueError("Invalid retention bounds")
    condition=[Job.state.in_(("done","cancelled")),Job.available<before,Job.group_id.is_(None),Job.payload!="null"]
    if names is not None:
        if isinstance(names,(str,bytes)):raise ValueError("Invalid handler selection")
        names=tuple(islice(names,101))
        if not 1<=len(names)<=100 or any(not isinstance(n,str) or not 1<=len(n)<=200 for n in names) or len(set(names))!=len(names):raise ValueError("Invalid handler selection")
        condition.append(Job.name.in_(names))
    with queue.db.transaction() as s:
        ids=list(s.scalars(select(Job.id).where(*condition).order_by(Job.id).limit(limit)))
        if not confirmed or not ids:return {"selected":ids,"redacted":0}
        count=s.execute(update(Job).where(Job.id.in_(ids),*condition).values(payload="null",error=None)).rowcount
        return {"selected":ids,"redacted":count}

def validate_retention(before,limit):
    if type(before) is not int or before<0 or type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid retention bounds")
    return before,limit

def retention_cutoff(age,*,clock):
    import math
    if type(age) is not int or age<1:raise ValueError("Invalid retention age")
    now=clock()
    if type(now) not in (float,int) or not math.isfinite(now) or now<age:raise ValueError("Invalid clock")
    return int(now-age)

def validate_selection(ids):
    if not isinstance(ids,(list,tuple)) or len(ids)>1000 or any(type(i) is not int or not 1<=i<2**63 for i in ids) or len(set(ids))!=len(ids):raise ValueError("Invalid selection")
    return tuple(ids)

def retention_preview(queue,*,before,limit=100,actor,authorize):
    validate_retention(before,limit)
    if actor is None or not callable(authorize) or authorize(actor,"preview") is not True:raise PermissionError("Retention denied")
    result=redact(queue,before=before,limit=limit)
    return {"before":before,"selected":validate_selection(result["selected"])}

def retention_report(preview):
    ids=validate_selection(preview["selected"])
    validate_retention(preview["before"],max(1,len(ids)))
    return {"selected_count":len(ids),"before":preview["before"]}

def select_retention_ids(queue,ids,*,before):
    ids=validate_selection(ids);validate_retention(before,max(1,len(ids)))
    if not ids:return ()
    condition=(Job.id.in_(ids),Job.state.in_(("done","cancelled")),Job.available<before,Job.group_id.is_(None),Job.payload!="null")
    with queue.db.transaction() as s:return tuple(s.scalars(select(Job.id).where(*condition).order_by(Job.id)))

def execute_retention(queue,preview,*,actor,authorize,confirmed):
    if confirmed is not True or actor is None or not callable(authorize) or authorize(actor,"redact") is not True:raise PermissionError("Retention denied")
    ids=validate_selection(preview["selected"]);before=preview["before"];validate_retention(before,max(1,len(ids)))
    if not ids:return {"selected":ids,"redacted":0}
    condition=(Job.id.in_(ids),Job.state.in_(("done","cancelled")),Job.available<before,Job.group_id.is_(None),Job.payload!="null")
    with queue.db.transaction() as s:
        count=s.execute(update(Job).where(*condition).values(payload="null",error=None)).rowcount
    return {"selected":ids,"redacted":count}

def retention_result(result):
    ids=validate_selection(result["selected"]);count=result["redacted"]
    if type(count) is not int or not 0<=count<=len(ids):raise ValueError("Invalid retention result")
    return {"selected_count":len(ids),"redacted":count,"skipped":len(ids)-count}

def require_complete_retention(result):
    report=retention_result(result)
    if report["skipped"]:raise RuntimeError("Retention incomplete")
    return report

def execute_retention_report(queue,preview,**options):
    return retention_result(execute_retention(queue,preview,**options))
