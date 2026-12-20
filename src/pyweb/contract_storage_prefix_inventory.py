def _keys(keys):
    if not isinstance(keys,(list,tuple)) or len(keys)>10000 or any(not isinstance(k,str) or not k for k in keys):
        raise ValueError("Invalid keys")
    return tuple(sorted(set(keys)))
def prefix_objects(keys,prefix):
    if not isinstance(prefix,str):
        raise ValueError("Invalid prefix")
    return tuple(k for k in _keys(keys) if k.startswith(prefix))
def prefix_count(keys,prefix):
    return len(prefix_objects(keys,prefix))
def prefix_exists(keys,prefix):
    return bool(prefix_objects(keys,prefix))
def relative_keys(keys,prefix):
    return tuple(k[len(prefix):] for k in prefix_objects(keys,prefix))
def immediate_children(keys,prefix):
    return tuple(sorted(set(k.split("/",1)[0] for k in relative_keys(keys,prefix) if k)))
