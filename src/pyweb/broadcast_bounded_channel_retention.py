from sqlalchemy import select,delete
from .distributed import Broadcast

def prune_channel(bus,channel,*,before,limit=500,confirmed=False):
    if not isinstance(channel,str) or not 1<=len(channel)<=160 or type(before) is not int or before<0 or type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid retention bounds")
    with bus.db.transaction() as s:
        conditions=(Broadcast.channel==channel,Broadcast.created<before)
        ids=list(s.scalars(select(Broadcast.id).where(*conditions).order_by(Broadcast.id).limit(limit)))
        if confirmed is not True or not ids:return {"selected":len(ids),"deleted":0}
        count=s.execute(delete(Broadcast).where(Broadcast.id.in_(ids),*conditions)).rowcount
        return {"selected":len(ids),"deleted":count}

def validate_retention(channel,before,limit):
    if not isinstance(channel,str) or not 1<=len(channel)<=160 or type(before) is not int or before<0 or type(limit) is not int or not 1<=limit<=1000:
        raise ValueError("Invalid retention policy")
    return channel,before,limit

def retention_cutoff(age,*,clock):
    import math
    now=clock()
    if type(age) is not int or age<1 or type(now) not in (float,int) or not math.isfinite(now) or now<age:
        raise ValueError("Invalid retention age")
    return int(now-age)

def validate_selection(ids):
    if not isinstance(ids,(tuple,list)) or len(ids)>1000 or any(type(i) is not int or i<1 for i in ids) or len(set(ids))!=len(ids):
        raise ValueError("Invalid selection")
    return tuple(ids)

def retention_preview(bus,channel,*,before,limit=500,actor,authorize):
    validate_retention(channel,before,limit)
    if actor is None or not callable(authorize) or authorize(actor,channel,"preview") is not True:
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
    if confirmed is not True or actor is None or not callable(authorize) or authorize(actor,row["channel"],"delete") is not True:raise PermissionError("Retention denied")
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
