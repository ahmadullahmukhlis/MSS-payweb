from sqlalchemy import select,delete
from .distributed import Broadcast

def prune_channel(bus,channel,*,before,limit=500,confirmed=False,after=0):
    if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(c)<32 or ord(c)==127 for c in channel) or type(before) is not int or not 0<=before<2**63 or type(limit) is not int or not 1<=limit<=1000 or type(confirmed) is not bool or type(after) is not int or not 0<=after<2**63:raise ValueError("Invalid retention bounds")
    with bus.db.transaction() as s:
        conditions=(Broadcast.channel==channel,Broadcast.created<before,Broadcast.id>after)
        ids=list(s.scalars(select(Broadcast.id).where(*conditions).order_by(Broadcast.id).limit(limit)))
        if not confirmed or not ids:return {"selected":len(ids),"deleted":0}
        count=s.execute(delete(Broadcast).where(Broadcast.id.in_(ids),*conditions)).rowcount
        return {"selected":len(ids),"deleted":count}

def validate_retention(channel,before,limit):
    if not isinstance(channel,str) or not 1<=len(channel)<=160 or type(before) is not int or before<0 or type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid retention bounds")
    return channel,before,limit

def validate_result(result):
    if not isinstance(result,dict) or type(result.get("selected")) is not int or type(result.get("deleted")) is not int or not 0<=result["deleted"]<=result["selected"]:raise ValueError("Invalid retention result")
    return result

def remaining_selected(result):
    result=validate_result(result)
    return result["selected"]-result["deleted"]

def authorize_retention(actor,channel,authorize):
    if actor is None or not callable(authorize) or authorize(actor,channel) is not True:raise PermissionError("Retention denied")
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

