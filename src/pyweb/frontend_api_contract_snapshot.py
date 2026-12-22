import json,hashlib,hmac,re
from itertools import islice

def contract_snapshot(app,*,paths,max_paths=1000,max_bytes=8388608,expected_sha256=None):
    if type(max_paths) is not int or not 1<=max_paths<=10000 or type(max_bytes) is not int or not 1<=max_bytes<=67108864 or isinstance(paths,(str,bytes)):
        raise ValueError("Invalid snapshot policy")
    if expected_sha256 is not None and (not isinstance(expected_sha256,str) or not re.fullmatch(r"[0-9a-f]{64}",expected_sha256)):
        raise ValueError("Invalid expected digest")
    rows=list(islice(paths,max_paths+1))
    if len(rows)>max_paths or any(not isinstance(p,str) or not p.startswith("/") or not p.isprintable() or len(p)>4096 for p in rows):
        raise ValueError("Invalid path inventory")
    schema=app.openapi()
    selected=set(rows)
    missing=selected-schema["paths"].keys()
    if missing:raise ValueError("Unknown API paths")
    result={"openapi":schema["openapi"],"paths":{p:schema["paths"][p] for p in sorted(selected)},"components":schema.get("components",{})}
    encoder=json.JSONEncoder(sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":"))
    chunks=[];size=0
    for chunk in encoder.iterencode(result):
        size+=len(chunk)
        if size>max_bytes:raise ValueError("Snapshot byte budget exceeded")
        chunks.append(chunk)
    encoded="".join(chunks)
    digest=hashlib.sha256(encoded.encode()).hexdigest()
    if expected_sha256 is not None and not hmac.compare_digest(digest,expected_sha256):
        raise ValueError("Snapshot digest mismatch")
    return {"json":encoded,"sha256":digest}

def select_paths(paths):
    from itertools import islice
    if isinstance(paths,str):raise ValueError("Expected path collection")
    rows=tuple(islice(paths,1001))
    if not rows or len(rows)>1000 or any(not isinstance(p,str) or not p.startswith("/") or len(p)>512 for p in rows) or len(set(rows))!=len(rows):raise ValueError("Invalid paths")
    return tuple(sorted(rows))

def encode_snapshot(schema,*,max_bytes=2097152):
    if type(max_bytes) is not int or not 1<=max_bytes<=16777216:raise ValueError("Invalid snapshot budget")
    if not isinstance(schema,dict) or not isinstance(schema.get("openapi"),str) or not isinstance(schema.get("paths"),dict) or not isinstance(schema.get("components"),dict):raise ValueError("Invalid schema")
    encoded=json.dumps(schema,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":"))
    if len(encoded.encode())>max_bytes:raise ValueError("Snapshot exceeds budget")
    return {"json":encoded,"sha256":hashlib.sha256(encoded.encode()).hexdigest()}

def verify_snapshot(snapshot,*,max_bytes=2097152):
    import hmac,re
    if type(max_bytes) is not int or not 1<=max_bytes<=16777216:raise ValueError("Invalid budget")
    if not isinstance(snapshot,dict) or set(snapshot)!={"json","sha256"} or not isinstance(snapshot["json"],str) or len(snapshot["json"].encode())>max_bytes or not isinstance(snapshot["sha256"],str) or not re.fullmatch("[0-9a-f]{64}",snapshot["sha256"]):raise ValueError("Invalid snapshot")
    schema=json.loads(snapshot["json"])
    expected=encode_snapshot(schema,max_bytes=max_bytes)
    if snapshot["json"]!=expected["json"] or not hmac.compare_digest(snapshot["sha256"],expected["sha256"]):raise ValueError("Snapshot digest mismatch")
    return schema

def checked_snapshot(app,paths,*,max_bytes=2097152):
    rows=select_paths(paths)
    schema=app.openapi()
    if not set(rows)<=schema["paths"].keys():raise ValueError("Unknown API paths")
    return encode_snapshot({"openapi":schema["openapi"],"paths":{p:schema["paths"][p] for p in rows},"components":schema.get("components",{})},max_bytes=max_bytes)

def operation_keys(snapshot):
    schema=verify_snapshot(snapshot)
    return tuple(sorted((method.upper(),path) for path,operations in schema["paths"].items() for method in operations if method in ("get","head","post","put","patch","delete","options","trace")))

def method_snapshot(snapshot,methods):
    if not isinstance(methods,(list,tuple)) or not methods or any(m not in ("GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS","TRACE") for m in methods):raise ValueError("Invalid methods")
    schema=verify_snapshot(snapshot);allowed={m.lower() for m in methods};paths={}
    verbs={"get","head","post","put","patch","delete","options","trace"}
    for path,items in schema["paths"].items():
        if allowed&items.keys():paths[path]={k:v for k,v in items.items() if k not in verbs or k in allowed}
    return encode_snapshot({**schema,"paths":paths})

def snapshot_changes(previous,current):
    a,b=map(verify_snapshot,(previous,current));x,y=set(operation_keys(previous)),set(operation_keys(current))
    return {"added":tuple(sorted(y-x)),"removed":tuple(sorted(x-y)),"changed":tuple(sorted((method,path) for method,path in x&y if a["paths"][path]!=b["paths"][path])),"components_changed":a["components"]!=b["components"]}

def require_digest(snapshot,digest):
    import hmac
    verify_snapshot(snapshot)
    if not isinstance(digest,str) or not hmac.compare_digest(snapshot["sha256"],digest):raise ValueError("Unexpected contract version")
    return snapshot

def snapshot_report(snapshot):
    schema=verify_snapshot(snapshot)
    return {"paths":len(schema["paths"]),"operations":len(operation_keys(snapshot)),"bytes":len(snapshot["json"].encode()),"sha256":snapshot["sha256"]}

def require_operations(snapshot,expected):
    if not isinstance(expected,(list,tuple)) or len(expected)>1000:raise ValueError("Invalid operation selection")
    missing=set(expected)-set(operation_keys(snapshot))
    if missing:raise ValueError("Required API operations missing")
    return snapshot

def operation_inventory(snapshot):
    schema=verify_snapshot(snapshot)
    return {(method,path):schema["paths"][path][method.lower()] for method,path in operation_keys(snapshot)}

def operation_security(snapshot,method,path):
    schema=verify_snapshot(snapshot)
    row=operation_inventory(snapshot)[method.upper(),path]
    return row.get("security",schema.get("security",[]))

def operation_anonymous(snapshot,method,path):
    security=operation_security(snapshot,method,path)
    return not security or any(not requirement for requirement in security)

def operation_security_report(snapshot):
    return {key:operation_anonymous(snapshot,*key) for key in operation_keys(snapshot)}

def require_authenticated_operations(snapshot,operations):
    for method,path in operations:
        if operation_anonymous(snapshot,method,path):raise ValueError("Operation permits anonymous access")
    return snapshot

def operation_response_codes(snapshot,method,path):
    row=operation_inventory(snapshot)[method.upper(),path]
    return tuple(sorted(row.get("responses",{})))

def require_response_codes(snapshot,method,path,codes):
    if not set(codes)<=set(operation_response_codes(snapshot,method,path)):raise ValueError("Required response missing")
    return snapshot

def operation_parameters(snapshot,method,path):
    schema=verify_snapshot(snapshot);item=schema["paths"][path]
    rows={}
    for parameter in [*item.get("parameters",[]),*item[method.lower()].get("parameters",[])]:
        if "$ref" in parameter:raise ValueError("Resolve parameter references before inspection")
        rows[parameter["in"],parameter["name"]]=parameter
    return rows

def operation_required_parameters(snapshot,method,path):
    return tuple(sorted(k for k,v in operation_parameters(snapshot,method,path).items() if v.get("required") is True))

def operation_release_report(previous,current):
    a,b=map(operation_inventory,(previous,current))
    common=a.keys()&b.keys()
    return {"removed":tuple(sorted(a.keys()-b.keys())),"added":tuple(sorted(b.keys()-a.keys())),"changed":tuple(sorted(k for k in common if a[k]!=b[k])),"newly_anonymous":tuple(sorted(k for k in common if not operation_anonymous(previous,*k) and operation_anonymous(current,*k)))}
