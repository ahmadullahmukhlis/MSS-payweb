def _pair(before,after):
    if not isinstance(before,dict) or not isinstance(after,dict) or any(not isinstance(k,str) for k in (*before,*after)):
        raise ValueError("Expected string-keyed records")
    return before,after

def added_fields(before,after):
    a,b=_pair(before,after)
    return tuple(sorted(b.keys()-a.keys()))

def removed_fields(before,after):
    a,b=_pair(before,after)
    return tuple(sorted(a.keys()-b.keys()))

def modified_fields(before,after):
    a,b=_pair(before,after)
    return tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))

def dirty_fields(before,after):
    return tuple(sorted(added_fields(before,after)+removed_fields(before,after)+modified_fields(before,after)))

def record_is_dirty(before,after):
    return bool(dirty_fields(before,after))
