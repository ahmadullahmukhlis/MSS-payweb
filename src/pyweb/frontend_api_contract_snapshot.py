import json,hashlib
def contract_snapshot(app,*,paths):
    schema=app.openapi()
    selected=set(paths)
    missing=selected-schema["paths"].keys()
    if missing:raise ValueError("Unknown API paths")
    result={"openapi":schema["openapi"],"paths":{p:schema["paths"][p] for p in sorted(selected)},"components":schema.get("components",{})}
    encoded=json.dumps(result,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":"))
    return {"json":encoded,"sha256":hashlib.sha256(encoded.encode()).hexdigest()}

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
