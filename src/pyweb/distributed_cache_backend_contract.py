import secrets

def verify_backend(cache):
    key="contract:"+secrets.token_hex(16)
    value={"probe":[1,True,None]}
    try:
        if cache.get(key,"absent")!="absent":raise RuntimeError("Unexpected existing key")
        cache.put(key,value,ttl=30)
        if cache.get(key)!=value:raise RuntimeError("Cache round trip failed")
        cache.forget(key)
        if cache.get(key,"absent")!="absent":raise RuntimeError("Cache invalidation failed")
        return True
    finally:cache.forget(key)

def validate_probe(value):
    import json
    raw=json.dumps(value,allow_nan=False,ensure_ascii=False,separators=(",",":")).encode()
    if len(raw)>65536:raise ValueError("Probe too large")
    return json.loads(raw)

def missing_operations(cache):
    return tuple(n for n in ("get","put","forget") if not callable(getattr(cache,n,None)))

def probe_key():
    return "contract:"+secrets.token_hex(16)

def roundtrip_probe(cache,value,*,ttl=30):
    import json
    if type(ttl) is not int or not 1<=ttl<=300:raise ValueError("Invalid TTL")
    value=validate_probe(value);key=probe_key();missing="missing:"+secrets.token_hex(16)
    if cache.get(key,missing)!=missing:raise RuntimeError("Probe collision")
    try:
        cache.put(key,value,ttl=ttl)
        actual=cache.get(key,missing)
        if json.dumps(actual,sort_keys=True,allow_nan=False)!=json.dumps(value,sort_keys=True,allow_nan=False):raise RuntimeError("Probe roundtrip failed")
        cache.forget(key)
        if cache.get(key,missing)!=missing:raise RuntimeError("Probe invalidation failed")
        return True
    finally:cache.forget(key)

def probe_defaults(cache):
    key=probe_key()
    if cache.get(key,"absent")!="absent":raise RuntimeError("Unexpected probe key")
    return cache.get(key,False) is False and cache.get(key,None) is None

def probe_types(cache):
    return {name:roundtrip_probe(cache,value) for name,value in (("null",None),("false",False),("zero",0),("unicode","سلام"),("list",[1,False]),("object",{"x":None}))}

def backend_report(cache):
    missing=missing_operations(cache)
    if missing:return {"ready":False,"missing":missing}
    try:
        defaults=probe_defaults(cache);types=probe_types(cache)
        return {"ready":defaults and all(types.values()),"defaults":defaults,"types":types}
    except Exception as exc:return {"ready":False,"error_type":type(exc).__name__}

def probe_backends(backends):
    if not isinstance(backends,dict) or not 1<=len(backends)<=50 or any(not isinstance(n,str) or not n for n in backends):raise ValueError("Invalid backends")
    return {n:backend_report(c) for n,c in backends.items()}

def unready_backends(reports):
    return tuple(sorted(n for n,r in reports.items() if r.get("ready") is not True))

def require_ready_backends(reports):
    if not reports or unready_backends(reports):raise RuntimeError("Cache readiness failed")
    return reports
