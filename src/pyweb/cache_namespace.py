import hashlib
import json
def scoped_key(namespace: str, *parts: str, version: int=1) -> str:
    if not isinstance(namespace,str) or not namespace or type(version) is not int or version<1 or any(not isinstance(p,str) for p in parts): raise ValueError("Invalid key components")
    if len(namespace)>512 or len(parts)>32 or any(len(part)>1024 for part in parts) or version>=2**63:
        raise ValueError("Cache key exceeds budget")
    payload=json.dumps([namespace,version,*parts],ensure_ascii=True,separators=(',',':'))
    return 'pyweb:'+hashlib.sha256(payload.encode()).hexdigest()

def scoped_key_batch(namespace,entries,*,version=1):
    if not isinstance(entries,(list,tuple)) or len(entries)>500 or any(not isinstance(e,(tuple,list)) for e in entries): raise ValueError('Invalid key inventory')
    return tuple(scoped_key(namespace,*e,version=version) for e in entries)

def scoped_key_mapping(namespace,entries,*,version=1):
    if not isinstance(entries,dict) or len(entries)>500 or any(not isinstance(k,str) or not isinstance(v,(tuple,list)) for k,v in entries.items()): raise ValueError('Invalid key mapping')
    return {k:scoped_key(namespace,*v,version=version) for k,v in entries.items()}

def is_scoped_key(value):
    import re
    return isinstance(value,str) and re.fullmatch(r'pyweb:[0-9a-f]{64}',value) is not None

def require_scoped_key(value):
    if not is_scoped_key(value): raise ValueError('Invalid scoped key')
    return value

def scoped_key_matches(key,namespace,*parts,version=1):
    from hmac import compare_digest
    return is_scoped_key(key) and compare_digest(key,scoped_key(namespace,*parts,version=version))

def scoped_key_versions(namespace,parts,versions):
    if not isinstance(parts,(tuple,list)) or not isinstance(versions,(tuple,list)) or len(versions)>100 or len(set(versions))!=len(versions): raise ValueError('Invalid version inventory')
    return {v:scoped_key(namespace,*parts,version=v) for v in versions}

def scoped_key_factory(namespace,*,version=1):
    scoped_key(namespace,version=version)
    return lambda *parts:scoped_key(namespace,*parts,version=version)

def scoped_key_digest(key):
    return require_scoped_key(key).split(':',1)[1]

def scoped_key_unique_batch(namespace,entries,*,version=1):
    keys=scoped_key_batch(namespace,entries,version=version)
    if len(set(keys))!=len(keys): raise ValueError('Duplicate scoped key')
    return keys

def scoped_key_partition(keys,partitions):
    if type(partitions) is not int or not 1<=partitions<=4096 or not isinstance(keys,(tuple,list)) or len(keys)>500: raise ValueError('Invalid partition policy')
    return {k:int(scoped_key_digest(k),16)%partitions for k in keys}
