import hashlib
import json
def scoped_key(namespace: str, *parts: str, version: int=1) -> str:
    if not isinstance(namespace,str) or not namespace or type(version) is not int or version<1 or any(not isinstance(p,str) for p in parts): raise ValueError("Invalid key components")
    payload=json.dumps([namespace,version,*parts],ensure_ascii=True,separators=(',',':'))
    return 'pyweb:'+hashlib.sha256(payload.encode()).hexdigest()
