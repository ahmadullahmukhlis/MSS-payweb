def _inventory(values):
    if not isinstance(values,dict) or len(values)>10000 or any(not isinstance(k,str) or not k or not isinstance(v,str) or len(v)!=64 or any(c not in "0123456789abcdef" for c in v) for k,v in values.items()):
        raise ValueError("Invalid artifact inventory")
    return values

def added_artifacts(before,after):
    return tuple(sorted(_inventory(after).keys()-_inventory(before).keys()))

def removed_artifacts(before,after):
    return tuple(sorted(_inventory(before).keys()-_inventory(after).keys()))

def modified_artifacts(before,after):
    before,after=_inventory(before),_inventory(after)
    return tuple(sorted(k for k in before.keys()&after.keys() if before[k]!=after[k]))

def unchanged_artifacts(before,after):
    before,after=_inventory(before),_inventory(after)
    return tuple(sorted(k for k in before.keys()&after.keys() if before[k]==after[k]))

def same_inventory(before,after):
    return _inventory(before)==_inventory(after)
