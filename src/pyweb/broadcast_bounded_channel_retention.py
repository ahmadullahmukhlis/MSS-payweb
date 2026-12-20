from sqlalchemy import select,delete
from .distributed import Broadcast
from .orm_tools import sync_call

def prune_channel(bus,channel,*,before,limit=500,confirmed=False,after=0):
    if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(c)<32 or ord(c)==127 for c in channel) or type(before) is not int or not 0<=before<2**63 or type(limit) is not int or not 1<=limit<=1000 or type(confirmed) is not bool or type(after) is not int or not 0<=after<2**63:raise ValueError("Invalid retention bounds")
    with bus.db.transaction() as s:
        conditions=(Broadcast.channel==channel,Broadcast.created<before,Broadcast.id>after)
        ids=list(s.scalars(select(Broadcast.id).where(*conditions).order_by(Broadcast.id).limit(limit)))
        if not confirmed or not ids:return {"selected":len(ids),"deleted":0}
        count=s.execute(delete(Broadcast).where(Broadcast.id.in_(ids),*conditions)).rowcount
        return {"selected":len(ids),"deleted":count}

def validate_retention(channel,before,limit):
    if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(c)<32 or ord(c)==127 for c in channel) or type(before) is not int or not 0<=before<2**63 or type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid retention bounds")
    return channel,before,limit

def validate_result(result):
    if not isinstance(result,dict) or type(result.get("selected")) is not int or type(result.get("deleted")) is not int or not 0<=result["deleted"]<=result["selected"]:raise ValueError("Invalid retention result")
    return result

def remaining_selected(result):
    result=validate_result(result)
    return result["selected"]-result["deleted"]

def authorize_retention(actor,channel,authorize):
    if actor is None or not callable(authorize) or sync_call(authorize,actor,channel) is not True:raise PermissionError("Retention denied")
    return channel

def preview_retention(bus,channel,*,before,limit=500,actor,authorize):
    validate_retention(channel,before,limit);authorize_retention(actor,channel,authorize)
    result=validate_result(prune_channel(bus,channel,before=before,limit=limit))
    return {"channel":channel,"before":before,**result,"possibly_truncated":result["selected"]==limit}

def prune_confirmed(bus,channel,*,before,limit=500,actor,authorize,confirmed=False):
    validate_retention(channel,before,limit);authorize_retention(actor,channel,authorize)
    if confirmed is not True:raise PermissionError("Explicit confirmation required")
    return validate_result(prune_channel(bus,channel,before=before,limit=limit,confirmed=True))

def retention_summary(results):
    results=tuple(validate_result(r) for r in results)
    return {"batches":len(results),"selected":sum(r["selected"] for r in results),"deleted":sum(r["deleted"] for r in results),"remaining_selected":sum(remaining_selected(r) for r in results)}

def prune_batches(bus,channel,*,before,limit=500,max_batches=10,actor,authorize,confirmed=False):
    validate_retention(channel,before,limit)
    if type(max_batches) is not int or not 1<=max_batches<=100:raise ValueError("Invalid batch budget")
    if confirmed is not True:raise PermissionError("Explicit confirmation required")
    rows=[]
    for _ in range(max_batches):
        row=prune_confirmed(bus,channel,before=before,limit=limit,actor=actor,authorize=authorize,confirmed=True)
        rows.append(row)
        if row["selected"]<limit or row["deleted"]!=row["selected"]:break
    return tuple(rows)

def prune_report(bus,channel,**options):
    rows=prune_batches(bus,channel,**options)
    return {"channel":channel,"results":rows,"summary":retention_summary(rows)}

def require_selected_deleted(result):
    if remaining_selected(result):raise RuntimeError("Selected broadcasts remain")
    return result


def retention_cutoff(age,*,clock):
    import math
    now=clock()
    if type(age) is not int or age<1 or type(now) not in (float,int) or not math.isfinite(now) or now<age:
        raise ValueError("Invalid retention age")
    return int(now-age)

def validate_selection(ids):
    if not isinstance(ids,(tuple,list)) or len(ids)>1000 or any(type(i) is not int or not 1<=i<2**63 for i in ids) or len(set(ids))!=len(ids):
        raise ValueError("Invalid selection")
    return tuple(ids)

def retention_preview(bus,channel,*,before,limit=500,actor,authorize):
    validate_retention(channel,before,limit)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,channel,"preview") is not True:
        raise PermissionError("Retention denied")
    with bus.db.transaction() as s:
        ids=tuple(s.scalars(select(Broadcast.id).where(Broadcast.channel==channel,Broadcast.created<before).order_by(Broadcast.id).limit(limit)))
    return {"channel":channel,"before":before,"ids":validate_selection(ids)}

def validate_preview(preview):
    if not isinstance(preview,dict) or set(preview)!={"channel","before","ids"}:raise ValueError("Invalid preview")
    ids=validate_selection(preview["ids"])
    validate_retention(preview["channel"],preview["before"],max(1,len(ids)))
    return {**preview,"ids":ids}

def preview_report(preview):
    row=validate_preview(preview)
    return {"channel":row["channel"],"before":row["before"],"selected":len(row["ids"])}

def execute_retention(bus,preview,*,actor,authorize,confirmed):
    row=validate_preview(preview)
    if confirmed is not True or actor is None or not callable(authorize) or sync_call(authorize,actor,row["channel"],"delete") is not True:raise PermissionError("Retention denied")
    ids=row["ids"]
    if not ids:return {"selected":0,"deleted":0}
    with bus.db.transaction() as s:
        count=s.execute(delete(Broadcast).where(Broadcast.id.in_(ids),Broadcast.channel==row["channel"],Broadcast.created<row["before"])).rowcount
    return {"selected":len(ids),"deleted":count}

def retention_result(result):
    a,b=result["selected"],result["deleted"]
    if type(a) is not int or type(b) is not int or not 0<=b<=a:raise ValueError("Invalid result")
    return {**result,"skipped":a-b}

def require_complete(result):
    report=retention_result(result)
    if report["skipped"]:raise RuntimeError("Retention incomplete")
    return report

def execute_report(bus,preview,**options):
    return retention_result(execute_retention(bus,preview,**options))
