"""Retry a bounded selection of failed standalone jobs atomically."""
import time
from sqlalchemy import select,update,tuple_
from .queue import Queue,Job
def retry_failed_jobs(queue,actor,identities,authorize,*,now=None,delay=0):
    if not isinstance(queue,Queue) or not callable(authorize):raise TypeError("Queue and policy required")
    if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=100 or any(type(i) is not int or not 1<=i<2**63 for i in identities) or len(set(identities))!=len(identities):
        raise ValueError("Invalid job selection")
    identities=retry_identity_selection(identities)
    stamp=int(time.time()) if now is None else now
    stamp=retry_schedule(stamp,delay)
    if actor is None:raise PermissionError("Retry denied")
    with queue.db.transaction() as s:
        rows=s.execute(select(Job.id,Job.name).where(Job.id.in_(identities),Job.state=="failed",Job.group_id.is_(None),Job.name.in_(tuple(queue.handlers))).order_by(Job.id).with_for_update()).all()
        if len(rows)!=len(identities) or any(sync_call(authorize,actor,i,n) is not True for i,n in rows):
            raise PermissionError("Job selection unavailable")
        count=s.execute(update(Job).where(tuple_(Job.id,Job.name).in_([tuple(row) for row in rows]),Job.state=="failed",Job.group_id.is_(None)).values(state="pending",attempts=0,error=None,available=stamp,lease_token=None,lease_until=None)).rowcount
        if count!=len(identities):raise RuntimeError("Concurrent job state change")
    return {"retried":sorted(identities)}

from .orm_tools import sync_call

def retry_identity_selection(identities):
    if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=100 or any(type(i) is not int or not 1<=i<2**63 for i in identities) or len(set(identities))!=len(identities):
        raise ValueError("Invalid job selection")
    return tuple(sorted(identities))

def retry_schedule(now,delay):
    if type(now) is not int or not 0<=now<2**31 or type(delay) is not int or not 0<=delay<=604800 or now+delay>=2**31:
        raise ValueError("Invalid retry schedule")
    return now+delay

def retry_preview(queue,actor,identities,authorize):
    ids=retry_identity_selection(identities)
    if not isinstance(queue,Queue) or not callable(authorize) or actor is None:
        raise PermissionError("Retry denied")
    with queue.db.transaction() as s:
        rows=s.execute(select(Job.id,Job.name,Job.attempts).where(Job.id.in_(ids),Job.state=="failed",Job.group_id.is_(None),Job.name.in_(tuple(queue.handlers))).order_by(Job.id)).all()
        if len(rows)!=len(ids) or any(sync_call(authorize,actor,i,n) is not True for i,n,a in rows):
            raise PermissionError("Job selection unavailable")
        return tuple({"id":i,"name":n,"attempts":a} for i,n,a in rows)

def retry_expected_attempts(rows):
    if not isinstance(rows,(list,tuple)) or not 1<=len(rows)<=100 or any(not isinstance(r,dict) or set(r)!={"id","name","attempts"} or not isinstance(r["name"],str) or not 1<=len(r['name'])<=200 or type(r["attempts"]) is not int or not 0<=r["attempts"]<2**31 for r in rows):
        raise ValueError("Invalid retry inventory")
    retry_identity_selection([r["id"] for r in rows])
    return {r["id"]:r["attempts"] for r in rows}

def retry_schedule_plan(queue,actor,identities,authorize,*,now,delay=0):
    available=retry_schedule(now,delay)
    return {"expected":retry_expected_attempts(retry_preview(queue,actor,identities,authorize)),"available":available}

def retry_conditional(queue,actor,expected,authorize,*,now,delay=0):
    if not isinstance(expected,dict) or any(type(v) is not int or v<0 for v in expected.values()):
        raise ValueError("Invalid attempt preconditions")
    ids=retry_identity_selection(list(expected))
    available=retry_schedule(now,delay)
    if not isinstance(queue,Queue) or not callable(authorize) or actor is None:
        raise PermissionError("Retry denied")
    with queue.db.transaction() as s:
        rows=s.execute(select(Job.id,Job.name,Job.attempts).where(Job.id.in_(ids),Job.state=="failed",Job.group_id.is_(None),Job.name.in_(tuple(queue.handlers))).order_by(Job.id).with_for_update()).all()
        if len(rows)!=len(ids) or any(sync_call(authorize,actor,i,n) is not True for i,n,a in rows):
            raise PermissionError("Job selection unavailable")
        if any(expected[i]!=a for i,n,a in rows): raise RuntimeError("Job attempt changed")
        match=tuple_(Job.id,Job.name,Job.attempts).in_([tuple(row) for row in rows])
        stmt=update(Job).where(match,Job.state=="failed",Job.group_id.is_(None)).values(
            state="pending",attempts=0,error=None,available=available,lease_token=None,lease_until=None)
        if s.execute(stmt.execution_options(synchronize_session=False)).rowcount!=len(ids):
            raise RuntimeError("Concurrent job state change")
    return {"retried":list(ids),"available":available}

def retry_delayed(queue,actor,identities,authorize,*,delay,now=None):
    now=int(time.time()) if now is None else now
    plan=retry_schedule_plan(queue,actor,identities,authorize,now=now,delay=delay)
    return retry_conditional(queue,actor,plan["expected"],authorize,now=now,delay=delay)

def retry_plan_digest(plan):
    import hashlib,json
    if not isinstance(plan,dict) or set(plan)!={"expected","available"} or not isinstance(plan["expected"],dict):
        raise ValueError("Invalid plan")
    ids=retry_identity_selection(list(plan["expected"]))
    if any(type(v) is not int or v<0 for v in plan["expected"].values()): raise ValueError("Invalid attempts")
    retry_schedule(plan["available"],0)
    return hashlib.sha256(json.dumps({"expected":[(i,plan["expected"][i]) for i in ids],"available":plan["available"]},separators=(",",":")).encode()).hexdigest()

def retry_confirmed_plan(queue,actor,plan,authorize,*,expected_digest,now):
    import hmac
    if not isinstance(expected_digest,str) or not expected_digest.isascii() or not hmac.compare_digest(retry_plan_digest(plan),expected_digest):
        raise ValueError("Retry plan changed")
    return retry_conditional(queue,actor,plan["expected"],authorize,now=now,delay=plan["available"]-now)

def retry_preview_summary(queue,actor,identities,authorize):
    from collections import Counter
    rows=retry_preview(queue,actor,identities,authorize)
    return {"count":len(rows),"handlers":dict(Counter(r["name"] for r in rows)),"total_attempts":sum(r["attempts"] for r in rows)}
