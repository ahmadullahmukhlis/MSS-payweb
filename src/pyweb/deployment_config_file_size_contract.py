import json
from pathlib import Path
def load_config(path,*,max_bytes=262144,required=()):
    if type(max_bytes) is not int or not 1<=max_bytes<=16777216:raise ValueError("Invalid byte budget")
    with Path(path).open("rb") as stream:raw=stream.read(max_bytes+1)
    if len(raw)>max_bytes:raise ValueError("Configuration exceeds budget")
    def pairs(items):
        result={}
        for k,v in items:
            if k in result:raise ValueError("Duplicate configuration key")
            result[k]=v
        return result
    def reject(value):raise ValueError("Nonfinite configuration value")
    data=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=reject)
    if not isinstance(data,dict) or any(key not in data for key in required):raise ValueError("Invalid configuration contract")
    return data

def validate_budget(max_bytes):
    if type(max_bytes) is not int or not 1<=max_bytes<=16777216:
        raise ValueError("Invalid byte budget")
    return max_bytes

def read_config_bytes(path,*,max_bytes=262144):
    validate_budget(max_bytes)
    with Path(path).open("rb") as stream:
        raw=stream.read(max_bytes+1)
    if len(raw)>max_bytes:
        raise ValueError("Configuration exceeds budget")
    return raw

def decode_config(raw,*,max_bytes=262144):
    import math
    validate_budget(max_bytes)
    if not isinstance(raw,bytes) or len(raw)>max_bytes:
        raise ValueError("Invalid configuration bytes")
    def pairs(items):
        result={}
        for k,v in items:
            if k in result:
                raise ValueError("Duplicate key")
            result[k]=v
        return result
    def reject(value):
        raise ValueError("Nonfinite value")
    def number(value):
        n=float(value)
        if not math.isfinite(n):
            raise ValueError("Nonfinite value")
        return n
    data=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=reject,parse_float=number)
    if not isinstance(data,dict):
        raise ValueError("Expected configuration object")
    return data

def validate_keys(data,*,required=(),allowed=None):
    if not isinstance(data,dict) or not set(required)<=data.keys() or (allowed is not None and not data.keys()<=set(allowed)):
        raise ValueError("Configuration key mismatch")
    return data

def validate_types(data,types):
    if not isinstance(types,dict) or any(not isinstance(t,type) for t in types.values()):
        raise ValueError("Invalid type contract")
    for k,t in types.items():
        if k not in data or type(data[k]) is not t:
            raise ValueError("Configuration type mismatch")
    return data

def load_checked(path,*,max_bytes=262144,required=(),allowed=None,types=None):
    data=decode_config(read_config_bytes(path,max_bytes=max_bytes),max_bytes=max_bytes)
    validate_keys(data,required=required,allowed=allowed)
    return validate_types(data,{} if types is None else types)

def config_digest(data):
    import hashlib
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def config_changes(previous,current):
    return {"added":tuple(sorted(current.keys()-previous.keys())),"removed":tuple(sorted(previous.keys()-current.keys())),"changed":tuple(sorted(k for k in previous.keys()&current.keys() if type(previous[k]) is not type(current[k]) or previous[k]!=current[k]))}

def config_report(path,*,max_bytes=262144):
    raw=read_config_bytes(path,max_bytes=max_bytes)
    data=decode_config(raw,max_bytes=max_bytes)
    return {"bytes":len(raw),"count":len(data),"keys":tuple(sorted(data))}

def require_config_digest(path,expected,**options):
    data=load_checked(path,**options)
    if config_digest(data)!=expected:
        raise ValueError("Configuration digest mismatch")
    return data
