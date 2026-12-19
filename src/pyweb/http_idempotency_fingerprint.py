"""Canonical request fingerprints for application idempotency stores."""
import hashlib
import json
from math import isfinite

def _json(value,depth=0):
    if depth>64:raise ValueError("Fingerprint nesting exceeded")
    if isinstance(value,dict):
        for k,v in value.items():
            if not isinstance(k,str):raise ValueError("Expected string JSON keys")
            _json(v,depth+1)
    elif isinstance(value,list):
        for item in value:_json(item,depth+1)
    elif value is not None and type(value) not in (str,int,float,bool):raise ValueError("Expected JSON value")
    elif type(value) is float and not isfinite(value):raise ValueError("Nonfinite JSON value")

def fingerprint(method,path,body,*,principal,query=None):
    if not isinstance(method,str) or method.upper() not in {"POST","PUT","PATCH","DELETE"}:raise ValueError("Unsupported method")
    if not isinstance(path,str) or not path.startswith("/") or len(path)>4096 or any(ord(c)<32 or ord(c)==127 for c in path):raise ValueError("Invalid path")
    if not isinstance(principal,str) or not principal or len(principal)>512 or any(ord(c)<32 or ord(c)==127 for c in principal):raise ValueError("Invalid principal")
    if query is not None and (not isinstance(query,str) or len(query)>8192 or any(ord(c)<32 or ord(c)==127 for c in query)):raise ValueError("Invalid query")
    _json(body)
    envelope=[principal,method.upper(),path,body]
    if query is not None:envelope.append(query)
    raw=json.dumps(envelope,sort_keys=True,allow_nan=False,separators=(",",":"),ensure_ascii=False).encode()
    if len(raw)>1048576:raise ValueError("Request exceeds fingerprint limit")
    return hashlib.sha256(raw).hexdigest()
