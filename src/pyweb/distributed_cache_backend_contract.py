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

def required_operations(cache):
    return tuple(n for n in ("get","put","forget") if not callable(getattr(cache,n,None)))

def probe_key():
    return "contract:"+secrets.token_hex(16)

def validate_probe_ttl(ttl):
    if type(ttl) is not int or not 1<=ttl<=300:raise ValueError("Invalid probe TTL")
    return ttl

def probe_value(cache,value,*,ttl=30):
    validate_probe_ttl(ttl)
    key=probe_key();sentinel=secrets.token_hex(32)
    if cache.get(key,sentinel)!=sentinel:raise RuntimeError("Probe key collision")
    try:
        cache.put(key,value,ttl=ttl)
        actual=cache.get(key,sentinel)
        if type(actual) is not type(value) or actual!=value:raise RuntimeError("Cache value mismatch")
        cache.forget(key)
        if cache.get(key,sentinel)!=sentinel:raise RuntimeError("Cache invalidation failed")
        return True
    finally:cache.forget(key)

def probe_types(cache,*,ttl=30):
    values={"null":None,"boolean":False,"integer":0,"text":"","mapping":{"x":[1,True,None]}}
    return {name:probe_value(cache,value,ttl=ttl) for name,value in values.items()}

def backend_report(cache,*,ttl=30):
    validate_probe_ttl(ttl);missing=required_operations(cache)
    if missing:return {"ready":False,"missing":missing}
    try:
        defaults=probe_defaults(cache)
        types=probe_types(cache,ttl=ttl)
        extra={name:roundtrip_probe(cache,value,ttl=ttl) for name,value in (("unicode","سلام"),("list",[1,False]))}
        return {"ready":defaults and all(types.values()) and all(extra.values()),"types":{**types,**extra},"defaults":defaults}
    except Exception as error:return {"ready":False,"error_type":type(error).__name__}

def probe_backends(backends,*,ttl=30):
    if not isinstance(backends,dict) or not 1<=len(backends)<=100 or any(not isinstance(n,str) or not n for n in backends):raise ValueError("Invalid backend selection")
    return {name:backend_report(cache,ttl=ttl) for name,cache in backends.items()}

def unready_backends(reports):
    return tuple(sorted(name for name,row in reports.items() if row.get("ready") is not True))

def require_ready(reports):
    if not reports or unready_backends(reports):raise RuntimeError("Cache readiness failed")
    return reports

def fleet_report(backends,*,ttl=30):
    reports=probe_backends(backends,ttl=ttl)
    return {"ready":not unready_backends(reports),"backends":reports,"unready":unready_backends(reports)}

def validate_probe(value):
    import json
    raw=json.dumps(value,allow_nan=False,ensure_ascii=False,separators=(",",":")).encode()
    if len(raw)>65536:raise ValueError("Probe too large")
    return json.loads(raw)

def missing_operations(cache):
    return tuple(n for n in ("get","put","forget") if not callable(getattr(cache,n,None)))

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

def require_ready_backends(reports):
    if not reports or unready_backends(reports):raise RuntimeError("Cache readiness failed")
    return reports
