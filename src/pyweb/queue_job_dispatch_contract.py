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
