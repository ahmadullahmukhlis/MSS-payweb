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
