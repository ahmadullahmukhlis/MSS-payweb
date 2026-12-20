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
