def _recipients(values):
    if not isinstance(values,(list,tuple)) or len(values)>10000 or any(not isinstance(v,str) or not v or len(v)>512 or any(ord(c)<32 or ord(c)==127 for c in v) for v in values):
        raise ValueError("Invalid recipients")
    return tuple(values)

def unique_recipients(values):
    return tuple(dict.fromkeys(_recipients(values)))

def exclude_recipients(values,excluded):
    excluded=set(_recipients(excluded))
    return tuple(v for v in unique_recipients(values) if v not in excluded)

def intersect_recipients(values,allowed):
    allowed=set(_recipients(allowed))
    return tuple(v for v in unique_recipients(values) if v in allowed)

def recipient_batches(values,size):
    if type(size) is not int or not 1<=size<=1000:
        raise ValueError("Invalid batch size")
    values=unique_recipients(values)
    return tuple(values[i:i+size] for i in range(0,len(values),size))

def duplicate_recipients(values):
    seen=set()
    duplicates={}
    for v in _recipients(values):
        if v in seen:
            duplicates[v]=None
        seen.add(v)
    return tuple(duplicates)
