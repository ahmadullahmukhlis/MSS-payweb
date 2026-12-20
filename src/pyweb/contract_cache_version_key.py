import json
import hashlib

def versioned_key(namespace, version, components):
    """Encode a typed key inventory without delimiter collisions."""
    if not isinstance(namespace,str) or not namespace or len(namespace)>128:
        raise ValueError("Invalid namespace")
    if type(version) is not int or not 0<=version<2**63:
        raise ValueError("Invalid version")
    if not isinstance(components,(tuple,list)) or len(components)>64:
        raise ValueError("Invalid components")
    if any(type(x) not in (str,int,bool,type(None)) or (isinstance(x,str) and len(x)>4096) or (type(x) is int and not -2**63<=x<2**63) for x in components):
        raise ValueError("Invalid component")
    raw=json.dumps([namespace,version,components],ensure_ascii=True,separators=(",",":")).encode()
    return "pyweb:v:"+hashlib.sha256(raw).hexdigest()
