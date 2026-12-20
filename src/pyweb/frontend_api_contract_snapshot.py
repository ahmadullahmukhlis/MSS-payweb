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
