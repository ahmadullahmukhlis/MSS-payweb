from collections.abc import Mapping
from itertools import islice

def redact(value,*,fields=("password","password_hash","authorization","token","secret","cookie"),max_depth=12,max_nodes=10000):
    if type(max_depth) is not int or not 1<=max_depth<=32 or type(max_nodes) is not int or not 1<=max_nodes<=100000 or isinstance(fields,(str,bytes)):raise ValueError("Invalid redaction policy")
    raw=tuple(islice(fields,257))
    if len(raw)>256 or any(not isinstance(name,str) or not 1<=len(name)<=256 for name in raw):raise ValueError("Invalid redaction fields")
    names=frozenset(name.casefold() for name in raw)
    remaining=max_nodes
    def charge():
        nonlocal remaining
        if remaining<=0:raise ValueError("Redaction node budget exceeded")
        remaining-=1
    def walk(node,depth):
        charge()
        if depth>=max_depth:return "[TRUNCATED]"
        if isinstance(node,Mapping):
            result={}
            for key,item in node.items():
                if not isinstance(key,(str,int,float,bool)) and key is not None:raise ValueError("Unsupported mapping key")
                name=str(key)
                if name in result:raise ValueError("Ambiguous mapping key")
                if name.casefold() in names:
                    charge()
                    result[name]="[REDACTED]"
                else:result[name]=walk(item,depth+1)
            return result
        if isinstance(node,(list,tuple)):return [walk(item,depth+1) for item in node]
        if node is None or isinstance(node,(str,int,float,bool)):return node
        return "[UNSUPPORTED]"
    return walk(value,0)

def normalize_field_names(fields):
    if not isinstance(fields,(list,tuple,set,frozenset)) or len(fields)>256 or any(not isinstance(n,str) or not n.strip() for n in fields):raise ValueError("Invalid sensitive fields")
    return frozenset(n.strip().casefold() for n in fields)

def sensitive_field(name,fields):
    return isinstance(name,str) and name.strip().casefold() in normalize_field_names(fields)

def bounded_redact(value,*,fields=("password","password_hash","authorization","token","secret","cookie"),max_depth=12,max_nodes=10000,max_text=4096):
    import math
    if type(max_depth) is not int or not 1<=max_depth<=32 or type(max_nodes) is not int or not 1<=max_nodes<=100000 or type(max_text) is not int or not 1<=max_text<=65536:raise ValueError("Invalid redaction budget")
    names=normalize_field_names(fields);nodes=0
    def walk(node,depth):
        nonlocal nodes
        nodes+=1
        if nodes>max_nodes:raise ValueError("Redaction node budget exceeded")
        if depth>=max_depth:return "[TRUNCATED]"
        if isinstance(node,Mapping):
            result={}
            for key,item in node.items():
                if not isinstance(key,str) or len(key)>max_text:raise ValueError("Invalid redaction key")
                if key.strip().casefold() in names:
                    nodes+=1
                    if nodes>max_nodes:raise ValueError("Redaction node budget exceeded")
                    result[key]="[REDACTED]"
                else:result[key]=walk(item,depth+1)
            return result
        if isinstance(node,(list,tuple)):return [walk(item,depth+1) for item in node]
        if isinstance(node,str):return node if len(node)<=max_text else "[TRUNCATED]"
        if type(node) is float:return node if math.isfinite(node) else "[UNSUPPORTED]"
        if node is None or type(node) in (int,bool):return node
        return "[UNSUPPORTED]"
    return walk(value,0)

def redact_json(value,**options):
    import json
    return json.dumps(bounded_redact(value,**options),ensure_ascii=True,allow_nan=False,separators=(",",":"))

def redact_records(records,*,maximum=100,**options):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid record budget")
    records=list(islice(records,maximum+1))
    if len(records)>maximum:raise ValueError("Record budget exceeded")
    return tuple(bounded_redact(record,**options) for record in records)

def redact_headers(headers,*,fields=("authorization","cookie","set-cookie","proxy-authorization","x-api-key")):
    return bounded_redact(headers,fields=fields,max_depth=3)

def redact_query(pairs,*,fields=("token","password","secret","api_key"),maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid query budget")
    pairs=list(islice(pairs,maximum+1));names=normalize_field_names(fields)
    if len(pairs)>maximum:raise ValueError("Query budget exceeded")
    result=[]
    for key,value in pairs:
        if not isinstance(key,str) or not isinstance(value,str):raise ValueError("Invalid query pair")
        result.append((key,"[REDACTED]" if key.strip().casefold() in names else value))
    return tuple(result)

def redaction_counts(value,**options):
    result=bounded_redact(value,**options)
    counts={"redacted":0,"truncated":0,"unsupported":0}
    markers={"[REDACTED]":"redacted","[TRUNCATED]":"truncated","[UNSUPPORTED]":"unsupported"}
    def walk(node):
        if isinstance(node,dict):
            for item in node.values():walk(item)
        elif isinstance(node,list):
            for item in node:walk(item)
        elif isinstance(node,str) and node in markers:counts[markers[node]]+=1
    walk(result)
    return counts

def redact_selected(value,allowed,**options):
    if not isinstance(value,Mapping) or not isinstance(allowed,(list,tuple)) or len(allowed)>256 or any(not isinstance(k,str) for k in allowed):raise ValueError("Invalid field selection")
    return bounded_redact({k:value[k] for k in allowed if k in value},**options)

def require_redaction_budget(value,*,maximum_bytes=65536,**options):
    if type(maximum_bytes) is not int or not 1<=maximum_bytes<=1048576:raise ValueError("Invalid byte budget")
    result=redact_json(value,**options)
    if len(result.encode("utf-8"))>maximum_bytes:raise ValueError("Redacted output exceeds budget")
    return result
