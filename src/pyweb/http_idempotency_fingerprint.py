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

def validate_key(key):
    import re
    if not isinstance(key,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}",key):raise ValueError("Invalid idempotency key")
    return key

def validate_digest(value):
    import re
    if not isinstance(value,str) or not re.fullmatch(r"[a-f0-9]{64}",value):raise ValueError("Invalid fingerprint")
    return value

def matches_fingerprint(left,right):
    import hmac
    return hmac.compare_digest(validate_digest(left),validate_digest(right))

def scoped_key(principal,key,namespace="default"):
    if not isinstance(principal,str) or not 1<=len(principal)<=512 or not isinstance(namespace,str) or not 1<=len(namespace)<=128:raise ValueError("Invalid key scope")
    return "idempotency:"+hashlib.sha256(json.dumps([namespace,principal,validate_key(key)],separators=(",",":")).encode()).hexdigest()

def body_digest(body,maximum=1048576):
    if not isinstance(body,bytes) or type(maximum) is not int or maximum<0 or len(body)>maximum:raise ValueError("Invalid body budget")
    return hashlib.sha256(body).hexdigest()

def binary_fingerprint(method,path,body,*,principal,media_type="application/octet-stream"):
    if not isinstance(media_type,str) or not 1<=len(media_type)<=256 or any(ord(c)<32 or ord(c)==127 for c in media_type):raise ValueError("Invalid content type")
    return fingerprint(method,path,{"body_sha256":body_digest(body),"media_type":media_type},principal=principal)

def query_fingerprint(method,path,body,*,principal,query):
    if not isinstance(query,(list,tuple)) or len(query)>100 or any(not isinstance(pair,(tuple,list)) or len(pair)!=2 or any(not isinstance(v,str) for v in pair) for pair in query):raise ValueError("Invalid query pairs")
    return fingerprint(method,path,{"query":[list(pair) for pair in query],"body":body},principal=principal)

def request_envelope(method,path,body,*,principal,key,namespace="default"):
    return {"key":scoped_key(principal,key,namespace),"fingerprint":fingerprint(method,path,body,principal=principal)}

def compare_envelopes(stored,current):
    if stored["key"]!=current["key"]:return "different_key"
    return "match" if matches_fingerprint(stored["fingerprint"],current["fingerprint"]) else "conflict"

def require_single_key(values):
    if not isinstance(values,(list,tuple)) or len(values)!=1:raise ValueError("Expected one idempotency key")
    return validate_key(values[0])
