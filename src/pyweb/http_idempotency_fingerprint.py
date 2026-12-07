"""Canonical request fingerprints for application idempotency stores."""
import hashlib
import json

def fingerprint(method,path,body,*,principal):
    if not isinstance(method,str) or method.upper() not in {"POST","PUT","PATCH","DELETE"}:
        raise ValueError("Unsupported method")
    if not isinstance(path,str) or not path.startswith("/") or len(path)>4096:
        raise ValueError("Invalid path")
    if not isinstance(principal,str) or not principal or len(principal)>512:
        raise ValueError("Invalid principal")
    raw=json.dumps([principal,method.upper(),path,body],sort_keys=True,allow_nan=False,separators=(",",":"),ensure_ascii=False).encode()
    if len(raw)>1048576: raise ValueError("Request exceeds fingerprint limit")
    return hashlib.sha256(raw).hexdigest()
