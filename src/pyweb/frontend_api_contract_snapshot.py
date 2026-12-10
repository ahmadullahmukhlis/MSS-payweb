import json,hashlib
def contract_snapshot(app,*,paths):
    schema=app.openapi()
    selected=set(paths)
    missing=selected-schema["paths"].keys()
    if missing:raise ValueError("Unknown API paths")
    result={"openapi":schema["openapi"],"paths":{p:schema["paths"][p] for p in sorted(selected)},"components":schema.get("components",{})}
    encoded=json.dumps(result,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":"))
    return {"json":encoded,"sha256":hashlib.sha256(encoded.encode()).hexdigest()}
