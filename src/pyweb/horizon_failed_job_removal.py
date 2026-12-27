"""Remove explicitly selected failed standalone jobs without touching live work."""
from sqlalchemy import select,delete
from .queue import Queue,Job

def forget_failed_jobs(queue,actor,identities,authorize):
    if not isinstance(queue,Queue) or not callable(authorize):
        raise TypeError("Queue and explicit authorization required")
    if actor is None:raise PermissionError("Removal denied")
    if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=100 or any(type(i) is not int or not 1<=i<2**63 for i in identities) or len(set(identities))!=len(identities):
        raise ValueError("Invalid job selection")
    identities=removal_selection(identities)
    condition=(Job.id.in_(identities),Job.state=="failed",Job.group_id.is_(None))
    with queue.db.transaction() as s:
        rows=s.execute(select(Job.id,Job.name).where(*condition).order_by(Job.id).with_for_update()).all()
        if len(rows)!=len(identities) or any(sync_call(authorize,actor,i,name) is not True for i,name in rows):
            raise PermissionError("Job selection unavailable")
        removed=s.execute(delete(Job).where(*condition)).rowcount
        if removed!=len(identities):raise RuntimeError("Concurrent job state change")
    return {"removed":removed}

from .orm_tools import sync_call

def removal_selection(identities):
    if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=100 or any(type(i) is not int or not 1<=i<2**63 for i in identities) or len(set(identities))!=len(identities):
        raise ValueError("Invalid job selection")
    return tuple(sorted(identities))

def removal_preview(queue,actor,identities,authorize):
    ids=removal_selection(identities)
    if not isinstance(queue,Queue) or actor is None or not callable(authorize): raise PermissionError("Removal denied")
    with queue.db.transaction() as s:
        rows=s.execute(select(Job.id,Job.name,Job.attempts,Job.available).where(Job.id.in_(ids),Job.state=="failed",Job.group_id.is_(None)).order_by(Job.id)).all()
        if len(rows)!=len(ids) or any(sync_call(authorize,actor,i,n) is not True for i,n,a,t in rows):
            raise PermissionError("Job selection unavailable")
        return validate_removal_rows(tuple({"id":i,"name":n,"attempts":a,"available":t} for i,n,a,t in rows))

def validate_removal_rows(rows):
    if not isinstance(rows,(tuple,list)) or not 1<=len(rows)<=100: raise ValueError("Invalid removal inventory")
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"id","name","attempts","available"} or not isinstance(row["name"],str) or not 1<=len(row["name"])<=200 or any(ord(c)<32 or ord(c)==127 for c in row['name']) or any(type(row[k]) is not int or not 0<=row[k]<2**63 for k in ("attempts","available")):
            raise ValueError("Invalid removal row")
    removal_selection([row["id"] for row in rows])
    return tuple(sorted((dict(row) for row in rows),key=lambda r:r["id"]))

def removal_digest(rows):
    import hashlib,json
    return hashlib.sha256(json.dumps(validate_removal_rows(rows),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def removal_review(queue,actor,identities,authorize):
    rows=removal_preview(queue,actor,identities,authorize)
    return {"jobs":rows,"digest":removal_digest(rows)}

def forget_reviewed_jobs(queue,actor,rows,authorize,*,expected_digest):
    import hmac
    rows=validate_removal_rows(rows)
    if not isinstance(expected_digest,str) or len(expected_digest)!=64 or not expected_digest.isascii() or not hmac.compare_digest(removal_digest(rows),expected_digest):
        raise ValueError("Removal plan changed")
    if not isinstance(queue,Queue) or actor is None or not callable(authorize): raise PermissionError("Removal denied")
    ids=[r["id"] for r in rows]
    with queue.db.transaction() as s:
        actual=s.execute(select(Job.id,Job.name,Job.attempts,Job.available).where(Job.id.in_(ids),Job.state=="failed",Job.group_id.is_(None)).order_by(Job.id).with_for_update()).all()
        if len(actual)!=len(rows) or any(sync_call(authorize,actor,i,n) is not True for i,n,a,t in actual): raise PermissionError("Job selection unavailable")
        if tuple(dict(zip(("id","name","attempts","available"),r)) for r in actual)!=rows: raise RuntimeError("Removal inventory changed")
        for row in rows:
            condition=(Job.id==row["id"],Job.name==row["name"],Job.attempts==row["attempts"],Job.available==row["available"],Job.state=="failed",Job.group_id.is_(None))
            if s.execute(delete(Job).where(*condition)).rowcount!=1: raise RuntimeError("Concurrent job state change")
    return {"removed":len(rows)}

def removal_preview_summary(rows):
    from collections import Counter
    rows=validate_removal_rows(rows)
    return {"count":len(rows),"handlers":dict(Counter(r["name"] for r in rows)),"attempts":sum(r["attempts"] for r in rows)}

def removal_select_before(rows,cutoff):
    if type(cutoff) is not int or cutoff<0: raise ValueError("Invalid cutoff")
    return tuple(r for r in validate_removal_rows(rows) if r["available"]<cutoff)

def removal_select_handlers(rows,names):
    if not isinstance(names,(tuple,list)) or not 1<=len(names)<=100 or any(not isinstance(v,str) or not v for v in names) or len(set(names))!=len(names): raise ValueError("Invalid handler selection")
    return tuple(r for r in validate_removal_rows(rows) if r["name"] in names)

def removal_change_report(before,after):
    a,b=({r["id"]:r for r in validate_removal_rows(rows)} for rows in (before,after))
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(i for i in a.keys()&b.keys() if a[i]!=b[i]))}
