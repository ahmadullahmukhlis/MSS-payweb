import json
from itertools import islice
import hashlib,hmac,re,math
from collections.abc import Mapping

def _public_inventory(allowed,maximum):
    if isinstance(allowed,(str,bytes)):raise ValueError("Expected public configuration names")
    try:names=tuple(islice(iter(allowed),maximum+1))
    except TypeError:raise ValueError("Expected public configuration names") from None
    if len(names)>maximum or any(not isinstance(n,str) or not 8<=len(n)<=128 or not n.startswith("PUBLIC_") or not n.isascii() or not n.isidentifier() for n in names) or len(set(names))!=len(names):
        raise ValueError("Invalid public configuration selection")
    return names

def _scalar(value,max_bytes):
    if type(value) not in (str,int,float,bool,type(None)):raise ValueError("Scalar public values required")
    if type(value) is str:
        if len(value)>max_bytes:raise ValueError("Configuration exceeds limit")
        try:value.encode("utf-8")
        except UnicodeError:raise ValueError("Invalid public value encoding") from None
    if type(value) is int and value.bit_length()>4096:raise ValueError("Invalid public integer")
    if type(value) is float and not math.isfinite(value):raise ValueError("Invalid public number")
    return value

def public_config(values,*,allowed,max_bytes=16384,maximum=1000):
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576 or type(maximum) is not int or not 1<=maximum<=10000 or not isinstance(values,Mapping):
        raise ValueError("Invalid limit or configuration")
    names=_public_inventory(allowed,maximum)
    fragments=[];total=2
    for name in sorted(names):
        value=_scalar(values[name],max_bytes)
        fragment=json.dumps(name)+":"+json.dumps(value,allow_nan=False,separators=(",",":"))
        total+=len(fragment.encode("utf-8"))+bool(fragments)
        if total>max_bytes:raise ValueError("Configuration exceeds limit")
        fragments.append(fragment)
    if total>max_bytes:raise ValueError("Configuration exceeds limit")
    return "{"+",".join(fragments)+"}"

def public_config_manifest(values,*,allowed,max_bytes=16384,maximum=1000,expected_sha256=None):
    """Return deterministic exported JSON and digest; only explicitly public values."""
    if expected_sha256 is not None and (not isinstance(expected_sha256,str) or not re.fullmatch(r"[0-9a-f]{64}",expected_sha256)):
        raise ValueError("Invalid expected digest")
    encoded=public_config(values,allowed=allowed,max_bytes=max_bytes,maximum=maximum)
    raw=encoded.encode("utf-8")
    digest=hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and not hmac.compare_digest(expected_sha256,digest):
        raise ValueError("Public configuration digest mismatch")
    return {"json":encoded,"sha256":digest,"bytes":len(raw),"count":len(json.loads(encoded))}

def public_names(allowed):
    return _public_inventory(allowed,256)

def missing_public_names(values,allowed):
    return tuple(n for n in public_names(allowed) if n not in values)

def public_values(values,*,allowed,max_bytes=16384):
    return json.loads(public_config(values,allowed=public_names(allowed),max_bytes=max_bytes))

def public_defaults(values,defaults,*,allowed,max_bytes=16384):
    names=public_names(allowed)
    return public_values({name:values[name] if name in values else defaults[name] for name in names},allowed=names,max_bytes=max_bytes)

def typed_public_values(values,schema,*,max_bytes=16384):
    if not isinstance(schema,dict) or any(t not in (str,int,float,bool,type(None)) for t in schema.values()):raise ValueError("Expected public schema")
    schema=dict(schema)
    data=public_values(values,allowed=schema,max_bytes=max_bytes)
    for name,expected in schema.items():
        if expected not in (str,int,float,bool,type(None)) or type(data[name]) is not expected:raise ValueError("Invalid public configuration type")
    return data

def public_config_digest(values,*,allowed,max_bytes=16384):
    import hashlib
    data=public_config(values,allowed=public_names(allowed),max_bytes=max_bytes)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()

def public_config_etag(values,*,allowed,max_bytes=16384):
    return '"'+public_config_digest(values,allowed=allowed,max_bytes=max_bytes)+'"'

def public_config_size(values,*,allowed,max_bytes=16384):
    return len(public_config(values,allowed=public_names(allowed),max_bytes=max_bytes).encode("utf-8"))

def public_config_changes(previous,current,*,allowed,max_bytes=16384):
    names=public_names(allowed)
    left=public_values(previous,allowed=names,max_bytes=max_bytes)
    right=public_values(current,allowed=names,max_bytes=max_bytes)
    return tuple(n for n in names if type(left[n]) is not type(right[n]) or left[n]!=right[n])

def public_config_response(values,*,allowed,max_bytes=16384):
    from starlette.responses import Response
    import hashlib
    encoded=public_config(values,allowed=public_names(allowed),max_bytes=max_bytes)
    return Response(encoded,media_type="application/json",headers={"Cache-Control":"no-store","ETag":'"'+hashlib.sha256(encoded.encode()).hexdigest()+'"',"X-Content-Type-Options":"nosniff"})

def public_config_count(values,*,allowed,**options):
    return len(public_values(values,allowed=allowed,**options))

def public_config_remaining(values,*,allowed,max_bytes=16384):
    return max_bytes-public_config_size(values,allowed=allowed,max_bytes=max_bytes)

def public_config_types(values,*,allowed,**options):
    return {k:type(v).__name__ for k,v in public_values(values,allowed=allowed,**options).items()}

def public_config_select(values,*,allowed,selection,**options):
    names=public_names(allowed);selected=public_names(selection)
    if not set(selected)<=set(names): raise ValueError('Selection not allowed')
    return public_values(values,allowed=selected,**options)

def public_config_equal(left,right,*,allowed,**options):
    return not public_config_changes(left,right,allowed=allowed,**options)

def public_config_require_values(values,expected,*,max_bytes=16384):
    if not isinstance(expected,dict): raise ValueError('Invalid expected values')
    actual=public_values(values,allowed=list(expected),max_bytes=max_bytes)
    if any(type(actual[k]) is not type(v) or actual[k]!=v for k,v in expected.items()): raise ValueError('Public value mismatch')
    return actual

def public_config_schema_report(values,schema,*,max_bytes=16384):
    if not isinstance(schema,dict) or any(t not in (str,int,float,bool,type(None)) for t in schema.values()): raise ValueError('Invalid schema')
    names=public_names(schema);missing=missing_public_names(values,names)
    actual=public_values(values,allowed=[k for k in names if k not in missing],max_bytes=max_bytes)
    errors=tuple(k for k,v in actual.items() if type(v) is not schema[k])
    return {'missing':missing,'type_errors':errors,'valid':not missing and not errors}

def public_config_safe_report(values,*,allowed,**options):
    manifest=public_config_manifest(values,allowed=public_names(allowed),**options)
    return {k:v for k,v in manifest.items() if k!='json'}

def public_config_require_unchanged(previous,current,*,allowed,**options):
    if not public_config_equal(previous,current,allowed=allowed,**options): raise ValueError('Public configuration changed')
    return True

def public_config_response_checked(values,schema,*,max_bytes=16384):
    data=typed_public_values(values,schema,max_bytes=max_bytes)
    return public_config_response(data,allowed=list(schema),max_bytes=max_bytes)

def public_config_rules(rules):
    if not isinstance(rules,dict):raise ValueError("Expected rules")
    public_names(rules)
    result={}
    for name,row in rules.items():
        if not isinstance(row,dict) or set(row)-{"type","check","default"} or row.get("type") not in (str,int,float,bool,type(None)):raise ValueError("Invalid rule")
        if "check" in row and not callable(row["check"]):raise ValueError("Invalid check")
        if "default" in row:
            if type(row["default"]) is not row["type"]:raise ValueError("Invalid default")
            _scalar(row["default"],1048576)
        result[name]=dict(row)
    return result

def public_config_rule_values(values,rules):
    rules=public_config_rules(rules)
    return {k:values[k] if k in values else v["default"] for k,v in rules.items()}

def public_config_validate_rules(values,rules,*,max_bytes=16384):
    from .orm_tools import sync_call
    rules=public_config_rules(rules);data=public_config_rule_values(values,rules)
    data=typed_public_values(data,{k:v["type"] for k,v in rules.items()},max_bytes=max_bytes)
    for key,row in rules.items():
        if "check" in row and sync_call(row["check"],data[key]) is not True:raise ValueError("Public configuration constraint failed")
    return data

def public_config_rule_report(values,rules):
    rules=public_config_rules(rules)
    return {"missing":tuple(k for k,v in rules.items() if k not in values and "default" not in v),"defaulted":tuple(k for k,v in rules.items() if k not in values and "default" in v)}

def public_config_rule_manifest(values,rules,**options):
    data=public_config_validate_rules(values,rules,**options)
    return public_config_manifest(data,allowed=data,**options)

def public_config_rule_response(values,rules,**options):
    data=public_config_validate_rules(values,rules,**options)
    return public_config_response(data,allowed=data,**options)

def public_config_rule_changes(previous,current):
    a,b=map(public_config_rules,(previous,current))
    return {"removed":tuple(sorted(a.keys()-b.keys())),"required_added":tuple(sorted(k for k in b.keys()-a.keys() if "default" not in b[k])),"type_changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]["type"] is not b[k]["type"]))}

def public_config_require_compatible_rules(previous,current):
    report=public_config_rule_changes(previous,current)
    if any(report.values()):raise ValueError("Incompatible public config rules")
    return report

def public_config_environment_values(environ,rules):
    rules=public_config_rules(rules);result={}
    for k,row in rules.items():
        if k not in environ:continue
        value=environ[k];kind=row["type"]
        if not isinstance(value,str) or len(value)>16384:raise ValueError("Expected bounded environment string")
        if kind is str:result[k]=value
        elif kind is bool:
            if value not in ("true","false"):raise ValueError("Invalid boolean")
            result[k]=value=="true"
        else:
            try:result[k]=json.loads(value)
            except (ValueError,RecursionError):raise ValueError("Invalid environment scalar") from None
            if type(result[k]) is not kind:raise ValueError("Invalid environment scalar")
    return public_config_validate_rules(result,rules)

def public_config_rule_router(values,rules,*,max_bytes=16384):
    from fastapi import APIRouter,Request
    from starlette.responses import Response
    data=public_config_validate_rules(values,rules,max_bytes=max_bytes)
    document=public_config_manifest(data,allowed=data,max_bytes=max_bytes)
    body=document["json"].encode("utf-8")
    headers={"Cache-Control":"no-store","ETag":'"'+document["sha256"]+'"',"X-Content-Type-Options":"nosniff","Content-Length":str(len(body))}
    router=APIRouter()
    @router.api_route("/frontend/config",methods=["GET","HEAD"])
    def configuration(request:Request):return Response(body if request.method=="GET" else b"",media_type="application/json",headers=headers)
    return router
