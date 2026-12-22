from sqlalchemy import update
from .queue import Job
from .orm_tools import sync_call

def cancel(queue,job_id,*,authorize,actor):
    if type(job_id) is not int or job_id<1:raise ValueError("Invalid job ID")
    with queue.db.transaction() as s:
        row=s.get(Job,job_id)
        if row is None or sync_call(authorize,actor,row) is not True:return False
        return s.execute(update(Job).where(Job.id==job_id,Job.group_id.is_(None),Job.state=="pending").values(state="cancelled",lease_until=None,lease_token=None)).rowcount==1

def validate_job_ids(ids):
    if not isinstance(ids,(list,tuple)) or not 1<=len(ids)<=100 or any(type(i) is not int or i<1 for i in ids) or len(set(ids))!=len(ids):raise ValueError("Invalid job selection")
    return tuple(ids)

def cancellation_preview(queue,job_id,*,authorize,actor):
    validate_job_ids([job_id])
    with queue.db.transaction() as s:
        row=s.get(Job,job_id)
        if row is None or sync_call(authorize,actor,row) is not True:return None
        return {"id":job_id,"eligible":row.state=="pending" and row.group_id is None}

def preview_cancellations(queue,ids,*,authorize,actor):
    return tuple(r for i in validate_job_ids(ids) if (r:=cancellation_preview(queue,i,authorize=authorize,actor=actor)) is not None)

def eligible_ids(previews):
    return tuple(r["id"] for r in previews if r["eligible"] is True)

def cancel_confirmed(queue,job_id,*,authorize,actor,confirmed=False):
    if confirmed is not True:raise PermissionError("Explicit confirmation required")
    return cancel(queue,job_id,authorize=authorize,actor=actor)

def cancel_many(queue,ids,*,authorize,actor,confirmed=False):
    if confirmed is not True:raise PermissionError("Explicit confirmation required")
    return {i:cancel_confirmed(queue,i,authorize=authorize,actor=actor,confirmed=True) for i in validate_job_ids(ids)}

def cancelled_ids(results):
    return tuple(i for i,v in results.items() if v is True)

def uncancelled_ids(results):
    return tuple(i for i,v in results.items() if v is not True)

def cancellation_report(results):
    return {"selected":len(results),"cancelled":cancelled_ids(results),"not_cancelled":uncancelled_ids(results)}

def cancel_many_report(queue,ids,*,authorize,actor,confirmed=False):
    return cancellation_report(cancel_many(queue,ids,authorize=authorize,actor=actor,confirmed=confirmed))

class CancellationConflict(RuntimeError):
    pass

def cancellation_plan(queue,ids,*,actor,authorize):
    ids=validate_job_ids(ids)
    if actor is None or not callable(authorize):raise PermissionError("Cancellation denied")
    with queue.db.transaction() as s:
        rows=[]
        for i in ids:
            row=s.get(Job,i)
            if row is None or sync_call(authorize,actor,row) is not True:raise PermissionError("Cancellation denied")
            rows.append({"id":i,"eligible":row.state=="pending" and row.group_id is None})
    return tuple(rows)

def cancellation_plan_report(plan):
    return {"selected":len(plan),"eligible":tuple(r["id"] for r in plan if r["eligible"] is True),"ineligible":tuple(r["id"] for r in plan if r["eligible"] is not True)}

def cancellation_require_eligible(plan):
    report=cancellation_plan_report(plan)
    if report["ineligible"]:raise CancellationConflict("Job not eligible")
    return report["eligible"]

def cancellation_plan_digest(plan):
    import json,hashlib
    return hashlib.sha256(json.dumps(plan,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def cancel_atomic(queue,ids,*,actor,authorize,confirmed=False):
    if confirmed is not True or actor is None or not callable(authorize):raise PermissionError("Cancellation denied")
    ids=validate_job_ids(ids)
    with queue.db.transaction() as s:
        for i in ids:
            row=s.get(Job,i)
            if row is None or sync_call(authorize,actor,row) is not True:raise PermissionError("Cancellation denied")
            if row.state!="pending" or row.group_id is not None:raise CancellationConflict("Job not eligible")
        for i in ids:
            if s.execute(update(Job).where(Job.id==i,Job.group_id.is_(None),Job.state=="pending").values(state="cancelled",lease_until=None,lease_token=None)).rowcount!=1:raise CancellationConflict("Job changed")
    return ids

def cancel_atomic_report(queue,ids,**options):
    cancelled=cancel_atomic(queue,ids,**options)
    return {"selected":len(cancelled),"cancelled":cancelled,"not_cancelled":()}

def cancellation_prepare(queue,ids,*,actor,authorize):
    plan=cancellation_plan(queue,ids,actor=actor,authorize=authorize)
    cancellation_require_eligible(plan)
    return {"plan":plan,"digest":cancellation_plan_digest(plan)}

def cancellation_confirm_plan(queue,ids,*,actor,authorize,expected):
    import hmac
    plan=cancellation_prepare(queue,ids,actor=actor,authorize=authorize)
    if not isinstance(expected,str) or len(expected)!=64 or not expected.isascii() or not hmac.compare_digest(plan["digest"],expected):raise CancellationConflict("Plan changed")
    return cancel_atomic(queue,ids,actor=actor,authorize=authorize,confirmed=True)

def cancellation_limit(ids,maximum):
    ids=validate_job_ids(ids)
    if type(maximum) is not int or not 1<=maximum<=100 or len(ids)>maximum:raise ValueError("Cancellation limit exceeded")
    return ids

def cancellation_service(queue,authorize,*,maximum=100):
    if not callable(authorize) or type(maximum) is not int or not 1<=maximum<=100:raise ValueError("Invalid cancellation policy")
    return lambda actor,ids,expected:cancellation_confirm_plan(queue,cancellation_limit(ids,maximum),actor=actor,authorize=authorize,expected=expected)

def cancellation_session_plan(session,ids,*,actor,authorize):
    ids=validate_job_ids(ids)
    if actor is None or not callable(authorize):raise PermissionError("Cancellation denied")
    rows=[]
    for identity in ids:
        row=session.get(Job,identity)
        if row is None or sync_call(authorize,actor,row) is not True:raise PermissionError("Cancellation denied")
        rows.append({"id":identity,"eligible":row.state=="pending" and row.group_id is None})
    return tuple(rows)

def cancellation_session_preview(session,ids,*,actor,authorize):
    rows=cancellation_session_plan(session,ids,actor=actor,authorize=authorize)
    return {"plan":rows,"digest":cancellation_plan_digest(rows)}

def cancellation_session_confirm(session,ids,expected,*,actor,authorize):
    import hmac
    preview=cancellation_session_preview(session,ids,actor=actor,authorize=authorize)
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(expected,preview["digest"]):raise CancellationConflict("Plan changed")
    return cancellation_require_eligible(preview["plan"])

def cancellation_session_apply(session,ids,expected,*,actor,authorize):
    if not session.in_transaction():raise RuntimeError("Transaction required")
    with session.begin_nested():
        checked=cancellation_session_confirm(session,ids,expected,actor=actor,authorize=authorize)
        for identity in checked:
            if session.execute(update(Job).where(Job.id==identity,Job.group_id.is_(None),Job.state=="pending").values(state="cancelled",lease_until=None,lease_token=None)).rowcount!=1:raise CancellationConflict("Job changed")
    return checked

def cancellation_transaction_apply(queue,ids,expected,*,actor,authorize):
    with queue.db.transaction() as session:return cancellation_session_apply(session,ids,expected,actor=actor,authorize=authorize)

def cancellation_transaction_preview(queue,ids,*,actor,authorize):
    with queue.db.transaction() as session:return cancellation_session_preview(session,ids,actor=actor,authorize=authorize)

def cancellation_plan_changes(previous,current):
    a={r["id"]:r["eligible"] for r in previous};b={r["id"]:r["eligible"] for r in current}
    return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b),"changed":tuple(k for k in a if k in b and a[k]!=b[k])}

def cancellation_result_require(results):
    report=cancellation_report(results)
    if report["not_cancelled"]:raise CancellationConflict("Cancellation incomplete")
    return report

def cancellation_session_service(queue,authorize):
    if not callable(authorize):raise TypeError("Expected policy")
    return lambda actor,ids,digest:cancellation_transaction_apply(queue,ids,digest,actor=actor,authorize=authorize)

def cancellation_confirmed_response(queue,ids,expected,*,actor,authorize):
    from starlette.responses import JSONResponse
    rows=cancellation_transaction_apply(queue,ids,expected,actor=actor,authorize=authorize)
    return JSONResponse({"cancelled":list(rows)},headers={"Cache-Control":"no-store"})
