"""Restrict operator-visible payload fields after the existing job authorization."""
from .queue_job_payload_inspection import inspect_job

def projected_job(queue,identity,*,actor,authorize,fields,maximum=32):
    if not callable(authorize) or type(maximum) is not int or not 1<=maximum<=100 or not isinstance(fields,(tuple,list)) or len(fields)>maximum or any(not isinstance(k,str) or not k or len(k)>128 for k in fields) or len(set(fields))!=len(fields):
        raise ValueError("Invalid payload projection")
    result=inspect_job(queue,identity,actor=actor,authorize=authorize,include_payload=bool(fields))
    if result is None or not fields:
        return result
    payload=result.pop("payload")
    if not isinstance(payload,dict):
        raise ValueError("Expected object payload")
    result["payload"]={k:payload[k] for k in fields if k in payload}
    return result

import json
from copy import deepcopy
from itertools import islice

def payload_field_inventory(fields,*,maximum=32):
    if type(maximum) is not int or not 1<=maximum<=100 or not isinstance(fields,(tuple,list)) or len(fields)>maximum or any(not isinstance(k,str) or not 1<=len(k)<=128 or any(ord(c)<32 or ord(c)==127 for c in k) for k in fields) or len(set(fields))!=len(fields):
        raise ValueError("Invalid payload projection")
    return tuple(fields)

def payload_field_policy(actor,fields,authorize_field,*,maximum=32):
    from .orm_tools import sync_call
    fields=payload_field_inventory(fields,maximum=maximum)
    if actor is None or not callable(authorize_field) or any(sync_call(authorize_field,actor,k) is not True for k in fields):
        raise PermissionError("Field access denied")
    return fields

def strict_projected_job(queue,identity,*,actor,authorize,authorize_field,fields,maximum=32,max_payload_bytes=65536):
    fields=payload_field_policy(actor,fields,authorize_field,maximum=maximum)
    if not callable(authorize):
        raise TypeError("Job policy required")
    from .orm_tools import sync_call
    return inspect_job(queue,identity,actor=actor,authorize=lambda a,row:sync_call(authorize,a,row) is True,include_payload=bool(fields),fields=fields if fields else None,max_payload_bytes=max_payload_bytes)

def require_projected_job(queue,identity,**policy):
    row=strict_projected_job(queue,identity,**policy)
    if row is None:
        raise LookupError("Job unavailable")
    return row

def require_payload_fields(queue,identity,*,fields,**policy):
    fields=payload_field_inventory(fields,maximum=policy.get("maximum",32))
    if not fields:
        raise ValueError("Fields required")
    row=require_projected_job(queue,identity,fields=fields,**policy)
    if set(row["payload"])!=set(fields):
        raise LookupError("Required payload fields unavailable")
    return row

def projected_job_aliases(queue,identity,*,aliases,**policy):
    if not isinstance(aliases,dict) or not 1<=len(aliases)<=32 or any(not isinstance(k,str) or not k.isidentifier() or len(k)>128 for k in aliases):
        raise ValueError("Invalid aliases")
    fields=payload_field_inventory(list(aliases.values()))
    row=require_payload_fields(queue,identity,fields=fields,**policy)
    row["payload"]={k:row["payload"][v] for k,v in aliases.items()}
    return row

def projected_jobs(queue,identities,*,maximum_jobs=100,**policy):
    if type(maximum_jobs) is not int or not 1<=maximum_jobs<=100 or not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=maximum_jobs or any(type(i) is not int or not 1<=i<2**63 for i in identities) or len(set(identities))!=len(identities):
        raise ValueError("Invalid job selection")
    return tuple(require_projected_job(queue,i,**policy) for i in identities)

def projected_job_json(queue,identity,*,maximum_bytes=65536,**policy):
    if type(maximum_bytes) is not int or not 1<=maximum_bytes<=1048576:
        raise ValueError("Invalid output budget")
    row=require_projected_job(queue,identity,**policy)
    result=json.dumps(row,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    if len(result.encode("utf-8"))>maximum_bytes:
        raise ValueError("Output exceeds budget")
    return result

def projected_job_redacted(queue,identity,*,redact,**policy):
    if not isinstance(redact,(tuple,list)) or any(not isinstance(k,str) for k in redact):
        raise ValueError("Invalid redaction fields")
    row=require_projected_job(queue,identity,**policy)
    if "payload" in row:
        row["payload"]={k:"[REDACTED]" if k in redact else deepcopy(v) for k,v in row["payload"].items()}
    return row

def projected_job_contract(queue,identity,*,types,**policy):
    if not isinstance(types,dict) or not 1<=len(types)<=32 or any(not isinstance(t,type) for t in types.values()):
        raise ValueError("Invalid field types")
    row=require_payload_fields(queue,identity,fields=list(types),**policy)
    if any(type(row["payload"][k]) is not t for k,t in types.items()):
        raise ValueError("Payload type mismatch")
    return row


def projected_jobs_json(queue,identities,*,maximum_jobs=100,maximum_bytes=1048576,**policy):
    """Export only authorized projections with an aggregate UTF-8 byte limit."""
    if type(maximum_bytes) is not int or not 2<=maximum_bytes<=16777216:
        raise ValueError("Invalid output budget")
    if type(maximum_jobs) is not int or not 1<=maximum_jobs<=100 or not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=maximum_jobs or any(type(i) is not int or not 1<=i<2**63 for i in identities) or len(set(identities))!=len(identities):
        raise ValueError("Invalid job selection")
    parts=[]
    size=2
    for identity in identities:
        raw=projected_job_json(queue,identity,maximum_bytes=min(maximum_bytes,1048576),**policy)
        size+=len(raw.encode("utf-8"))+bool(parts)
        if size>maximum_bytes:raise ValueError("Output exceeds budget")
        parts.append(raw)
    return "["+",".join(parts)+"]"
