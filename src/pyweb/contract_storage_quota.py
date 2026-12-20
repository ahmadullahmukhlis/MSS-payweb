def _size(n):
    if type(n) is not int or not 0<=n<2**63:
        raise ValueError("Invalid byte count")
    return n

def quota_remaining(used,limit):
    return max(0,_size(limit)-_size(used))

def quota_exceeded(used,limit):
    return _size(used)>_size(limit)

def upload_fits(used,limit,incoming):
    return _size(used)+_size(incoming)<=_size(limit)

def quota_percent(used,limit):
    used,limit=_size(used),_size(limit)
    return used*100/limit if limit else None

def projected_usage(used,incoming):
    return _size(_size(used)+_size(incoming))
