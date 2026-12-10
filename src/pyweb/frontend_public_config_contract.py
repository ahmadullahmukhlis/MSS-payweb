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
