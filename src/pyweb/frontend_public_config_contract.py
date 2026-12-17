import json
def public_config(values,*,allowed,max_bytes=16384):
    if type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid limit")
    names=tuple(allowed)
    if any(not isinstance(n,str) or not n.startswith("PUBLIC_") or not n.isascii() or not n.isidentifier() for n in names):raise ValueError("Only explicit PUBLIC_ names are permitted")
    data={name:values[name] for name in names}
    if any(type(v) not in (str,int,float,bool,type(None)) for v in data.values()):raise ValueError("Scalar public values required")
    encoded=json.dumps(data,allow_nan=False,sort_keys=True,separators=(",",":"))
    if len(encoded.encode())>max_bytes:raise ValueError("Configuration exceeds limit")
    return encoded

def public_names(allowed):
    from itertools import islice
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
