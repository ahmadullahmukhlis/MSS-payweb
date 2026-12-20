def _keys(keys):
    if not isinstance(keys,(list,tuple)) or len(keys)>10000 or any(not isinstance(k,str) or not k for k in keys):
        raise ValueError("Invalid job keys")
    return keys
def unique_jobs(keys):
    return tuple(dict.fromkeys(_keys(keys)))
def duplicate_jobs(keys):
    seen=set()
    duplicate={}
    for key in _keys(keys):
        if key in seen:
            duplicate[key]=None
        seen.add(key)
    return tuple(duplicate)
def duplicate_count(keys):
    return len(_keys(keys))-len(unique_jobs(keys))
def new_jobs(keys,existing):
    known=set(_keys(existing))
    return tuple(k for k in unique_jobs(keys) if k not in known)
def duplicate_ratio(keys):
    return duplicate_count(keys)/len(keys) if _keys(keys) else 0.0
