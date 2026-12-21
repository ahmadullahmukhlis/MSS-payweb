import json
from itertools import islice
import hashlib,hmac,re

def public_config(values,*,allowed,max_bytes=16384,maximum=1000):
    if type(max_bytes) is not int or max_bytes<1 or type(maximum) is not int or not 1<=maximum<=10000 or isinstance(allowed,(str,bytes)):
        raise ValueError("Invalid limit")
    names=tuple(islice(allowed,maximum+1))
    if len(names)>maximum or any(not isinstance(n,str) or not n.startswith("PUBLIC_") or not n.isascii() or not n.isidentifier() for n in names) or len(set(names))!=len(names):
        raise ValueError("Only unique explicit PUBLIC_ names are permitted")
    data={name:values[name] for name in names}
    if any(type(v) not in (str,int,float,bool,type(None)) for v in data.values()):raise ValueError("Scalar public values required")
    encoded=json.dumps(data,allow_nan=False,sort_keys=True,separators=(",",":"))
    if len(encoded.encode())>max_bytes:raise ValueError("Configuration exceeds limit")
    return encoded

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
    from itertools import islice
    if isinstance(allowed,(str,bytes)):raise ValueError("Expected public configuration names")
    names=tuple(islice(allowed,257))
    if len(names)>256 or any(not isinstance(n,str) or not n.startswith("PUBLIC_") or not n.isascii() or not n.isidentifier() for n in names) or len(set(names))!=len(names):raise ValueError("Invalid public configuration selection")
    return names

def missing_public_names(values,allowed):
    return tuple(n for n in public_names(allowed) if n not in values)

def public_values(values,*,allowed,max_bytes=16384):
    return json.loads(public_config(values,allowed=public_names(allowed),max_bytes=max_bytes))

def public_defaults(values,defaults,*,allowed,max_bytes=16384):
    names=public_names(allowed)
    return public_values({name:values[name] if name in values else defaults[name] for name in names},allowed=names,max_bytes=max_bytes)

def typed_public_values(values,schema,*,max_bytes=16384):
    if not isinstance(schema,dict):raise ValueError("Expected public schema")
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
