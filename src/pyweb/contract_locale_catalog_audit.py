def _catalog(data):
    if not isinstance(data,dict) or len(data)>10000 or any(not isinstance(k,str) or not isinstance(v,str) for k,v in data.items()):
        raise ValueError("Invalid catalog")
    return data

def missing_keys(reference,actual):
    return tuple(sorted(_catalog(reference).keys()-_catalog(actual).keys()))

def extra_keys(reference,actual):
    return missing_keys(actual,reference)

def blank_keys(catalog):
    return tuple(sorted(k for k,v in _catalog(catalog).items() if not v.strip()))

def translated_ratio(reference,actual):
    reference,actual=_catalog(reference),_catalog(actual)
    return sum(k in actual and bool(actual[k].strip()) for k in reference)/len(reference) if reference else 1.0

def changed_keys(before,after):
    before,after=_catalog(before),_catalog(after)
    return tuple(sorted(k for k in before.keys()&after.keys() if before[k]!=after[k]))
