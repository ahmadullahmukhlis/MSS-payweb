import json
from math import isfinite

def _validate(value,depth=0):
    if depth>32: raise ValueError("Payload nesting exceeded")
    kind=type(value)
    if kind is dict:
        for key,item in value.items():
            if type(key) is not str: raise ValueError("JSON keys must be strings")
            _validate(item,depth+1)
    elif kind is list or kind is tuple:
        for item in value: _validate(item,depth+1)
    elif kind is float:
        if not isfinite(value): raise ValueError("Invalid JSON number")
    elif kind not in (str,int,bool,type(None)):
        raise ValueError("Unsupported JSON payload")

def dispatch_checked(queue,name,payload,*,max_bytes=65536,session=None):
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576: raise ValueError("Invalid payload limit")
    if not isinstance(name,str) or name not in queue.handlers: raise ValueError("Unknown handler")
    _validate(payload)
    raw=json.dumps(payload,allow_nan=False,separators=(",",":"))
    if len(raw.encode("utf-8"))>max_bytes: raise ValueError("Payload too large")
    return queue.dispatch(name,json.loads(raw),session=session)

def prepare_payload(payload,*,max_bytes=65536):
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576: raise ValueError('Invalid payload limit')
    _validate(payload);raw=json.dumps(payload,allow_nan=False,separators=(',',':')).encode('utf-8')
    if len(raw)>max_bytes: raise ValueError('Payload too large')
    return json.loads(raw)

def payload_size(payload,*,max_bytes=65536):
    return len(json.dumps(prepare_payload(payload,max_bytes=max_bytes),allow_nan=False,separators=(',',':')).encode())

def payload_digest(payload,*,max_bytes=65536):
    import hashlib
    return hashlib.sha256(json.dumps(prepare_payload(payload,max_bytes=max_bytes),sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()

def prepare_dispatch(queue,name,payload,*,max_bytes=65536):
    if not isinstance(name,str) or name not in queue.handlers: raise ValueError('Unknown handler')
    return {'name':name,'payload':prepare_payload(payload,max_bytes=max_bytes)}

def prepare_dispatch_batch(queue,requests,*,max_bytes=65536,max_total=1048576,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000 or type(max_total) is not int or not 1<=max_total<=16777216: raise ValueError('Invalid batch policy')
    rows=tuple(islice(requests,maximum+1))
    if len(rows)>maximum: raise ValueError('Batch budget exceeded')
    result=[];used=0
    for row in rows:
        if not isinstance(row,dict) or set(row)!={'name','payload'}: raise ValueError('Invalid dispatch')
        item=prepare_dispatch(queue,**row,max_bytes=max_bytes);used+=payload_size(item['payload'],max_bytes=max_bytes)
        if used>max_total: raise ValueError('Batch bytes exceeded')
        result.append(item)
    return tuple(result)

def dispatch_batch_checked(queue,requests,*,session,**limits):
    if session is None or not callable(getattr(session,'in_transaction',None)) or not session.in_transaction(): raise ValueError('Active transaction required')
    rows=prepare_dispatch_batch(queue,requests,**limits)
    return tuple(queue.dispatch(v['name'],v['payload'],session=session) for v in rows)

def dispatch_authorized_checked(queue,name,payload,*,actor,authorize,session=None,max_bytes=65536):
    from copy import deepcopy
    from .orm_tools import sync_call
    row=prepare_dispatch(queue,name,payload,max_bytes=max_bytes)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,name,deepcopy(row['payload'])) is not True: raise PermissionError('Dispatch denied')
    return queue.dispatch(name,row['payload'],session=session)

def dispatch_payload_contract(payload,*,required=(),allowed=None,max_bytes=65536):
    row=prepare_payload(payload,max_bytes=max_bytes)
    if not isinstance(required,(tuple,list)) or len(required)>1000 or any(not isinstance(k,str) for k in required) or allowed is not None and (not isinstance(allowed,(tuple,list)) or len(allowed)>1000 or any(not isinstance(k,str) for k in allowed) or not set(required)<=set(allowed)): raise ValueError('Invalid contract')
    if not isinstance(row,dict) or not set(required)<=row.keys() or allowed is not None and not row.keys()<=set(allowed): raise ValueError('Payload contract mismatch')
    return row

def dispatch_contract_checked(queue,name,payload,*,session=None,required=(),allowed=None,max_bytes=65536):
    row=dispatch_payload_contract(payload,required=required,allowed=allowed,max_bytes=max_bytes)
    return dispatch_checked(queue,name,row,session=session,max_bytes=max_bytes)

def dispatch_batch_report(queue,requests,**limits):
    from collections import Counter
    rows=prepare_dispatch_batch(queue,requests,**limits)
    return {'count':len(rows),'handlers':dict(Counter(v['name'] for v in rows)),'bytes':sum(payload_size(v['payload'],max_bytes=limits.get('max_bytes',65536)) for v in rows)}
