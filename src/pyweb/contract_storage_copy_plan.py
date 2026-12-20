def _inventory(values):
    if not isinstance(values,dict) or len(values)>10000 or any(not isinstance(k,str) or not k or not isinstance(v,str) or not v for k,v in values.items()):
        raise ValueError("Invalid inventory")
    return values
def missing_objects(source,target):
    return tuple(sorted(_inventory(source).keys()-_inventory(target).keys()))
def stale_objects(source,target):
    a,b=_inventory(source),_inventory(target)
    return tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))
def copy_objects(source,target):
    return tuple(sorted(missing_objects(source,target)+stale_objects(source,target)))
def extra_objects(source,target):
    return missing_objects(target,source)
def inventory_synced(source,target):
    return not copy_objects(source,target) and not extra_objects(source,target)
