from urllib.parse import urlsplit
from itertools import islice
import re
from starlette.middleware.cors import CORSMiddleware
from .core import ServiceProvider

def _items(values,limit):
    if isinstance(values,(str,bytes)):raise ValueError("Expected collection")
    rows=tuple(islice(values,limit+1))
    if len(rows)>limit or any(not isinstance(v,str) or not 1<=len(v)<=512 for v in rows):raise ValueError("Invalid CORS inventory")
    return rows

class CorsPolicyProvider(ServiceProvider):
    def __init__(self,origins,*,methods=("GET",),headers=(),credentials=False,max_age=600):
        origins=_items(origins,100)
        methods=_items(methods,32)
        headers=_items(headers,128)
        if not origins or not methods or type(credentials) is not bool or type(max_age) is not int or not 0<=max_age<=86400:raise ValueError("Invalid CORS configuration")
        for origin in origins:
            if any(ord(c)<33 or ord(c)>126 for c in origin) or "\\" in origin or "?" in origin or "#" in origin:raise ValueError("Explicit origin required")
            p=urlsplit(origin)
            if p.scheme not in ("http","https") or not p.hostname or p.username is not None or p.password is not None or p.path or "%" in p.netloc or p.port==0 or p.netloc.endswith(":"):raise ValueError("Explicit origin required")
        if any(not re.fullmatch(r"[A-Z]+",m) and m!="*" for m in methods) or any(not re.fullmatch(r"[!#$%&'+.^_|~0-9A-Za-z*-]+",h) for h in headers):raise ValueError("Invalid CORS method or header")
        self.options=dict(allow_origins=list(dict.fromkeys(origins)),allow_methods=list(dict.fromkeys(methods)),allow_headers=list(dict.fromkeys(headers)),allow_credentials=credentials,max_age=max_age)
    def boot(self,app):
        if app.settings.cors_origins:raise ValueError("Disable built-in CORS before installing policy")
        app.add_middleware(CORSMiddleware,**self.options)

def cors_policy_document(provider):
    if not isinstance(provider,CorsPolicyProvider): raise TypeError("Expected policy")
    o=provider.options
    return {"origins":tuple(o["allow_origins"]),"methods":tuple(o["allow_methods"]),"headers":tuple(o["allow_headers"]),"credentials":o["allow_credentials"],"max_age":o["max_age"]}

def cors_policy_from_document(document):
    if not isinstance(document,dict) or set(document)!={"origins","methods","headers","credentials","max_age"}: raise ValueError("Invalid document")
    return CorsPolicyProvider(**document)

def cors_origin_allowed(provider,origin):
    return origin in cors_policy_document(provider)["origins"]

def cors_method_allowed(provider,method):
    if not isinstance(method,str) or not re.fullmatch(r"[A-Z]+",method): raise ValueError("Invalid method")
    methods=cors_policy_document(provider)["methods"]
    return method in methods or "*" in methods and method in ("DELETE","GET","HEAD","OPTIONS","PATCH","POST","PUT")

def cors_header_names(values):
    rows=_items(values,128)
    if any(not re.fullmatch(r"[!#$%&'+.^_\x60|~0-9A-Za-z-]+",v) for v in rows): raise ValueError("Invalid header")
    return tuple(dict.fromkeys(v.lower() for v in rows))

def cors_headers_allowed(provider,headers):
    requested=cors_header_names(headers)
    allowed=set(v.lower() for v in cors_policy_document(provider)["headers"])|{"accept","accept-language","content-language","content-type"}
    return "*" in allowed or set(requested)<=allowed

def cors_preflight_report(provider,origin,method,headers=()):
    a,b,c=cors_origin_allowed(provider,origin),cors_method_allowed(provider,method),cors_headers_allowed(provider,headers)
    return {"allowed":a and b and c,"origin":a,"method":b,"headers":c}

def cors_require_preflight(provider,origin,method,headers=()):
    result=cors_preflight_report(provider,origin,method,headers)
    if not result["allowed"]: raise PermissionError("CORS preflight denied")
    return result

def cors_policy_restrict(provider,*,origins,methods,headers):
    old=cors_policy_document(provider)
    proposed=CorsPolicyProvider(origins,methods=methods,headers=headers,credentials=old["credentials"],max_age=old["max_age"])
    row=cors_policy_document(proposed)
    old_methods=set(cors_policy_methods(provider));new_methods=set(cors_policy_methods(proposed))
    old_headers=set(cors_policy_headers(provider));new_headers=set(cors_policy_headers(proposed))
    if (not set(row["origins"])<=set(old["origins"]) or not new_methods<=old_methods
            or "*" not in old_headers and not new_headers<=old_headers):
        raise ValueError("CORS expansion forbidden")
    return proposed

def cors_policy_changes(before,after):
    a,b=map(cors_policy_document,(before,after))
    return {k:(a[k],b[k]) for k in a if a[k]!=b[k]}

def cors_policy_digest(provider):
    import hashlib,json
    return hashlib.sha256(json.dumps(cors_policy_document(provider),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def cors_policy_origins(provider):
    return cors_policy_document(provider)['origins']

def cors_policy_methods(provider):
    methods=cors_policy_document(provider)['methods']
    return ('DELETE','GET','HEAD','OPTIONS','PATCH','POST','PUT') if '*' in methods else tuple(methods)

def cors_policy_headers(provider):
    return tuple(sorted(set(v.lower() for v in cors_policy_document(provider)['headers'])|{'accept','accept-language','content-language','content-type'}))

def cors_policy_missing_origins(provider,origins):
    rows=_items(origins,100)
    return tuple(v for v in dict.fromkeys(rows) if not cors_origin_allowed(provider,v))

def cors_policy_missing_methods(provider,methods):
    return tuple(v for v in dict.fromkeys(_items(methods,32)) if not cors_method_allowed(provider,v))

def cors_policy_missing_headers(provider,headers):
    return tuple(v for v in cors_header_names(headers) if not cors_headers_allowed(provider,[v]))

def cors_preflight_batch(provider,requests):
    if not isinstance(requests,(tuple,list)) or len(requests)>100 or any(not isinstance(v,dict) or not {'origin','method'}<=v.keys() or not v.keys()<={'origin','method','headers'} for v in requests): raise ValueError('Invalid preflight requests')
    return tuple(cors_preflight_report(provider,**v) for v in requests)

def cors_require_preflight_batch(provider,requests):
    rows=cors_preflight_batch(provider,requests)
    if any(not v['allowed'] for v in rows): raise PermissionError('CORS preflight denied')
    return rows

def cors_policy_review(provider,*,origins=(),methods=(),headers=()):
    missing={'origins':cors_policy_missing_origins(provider,origins),'methods':cors_policy_missing_methods(provider,methods),'headers':cors_policy_missing_headers(provider,headers)}
    return {**missing,'ready':not any(missing.values()),'digest':cors_policy_digest(provider)}
