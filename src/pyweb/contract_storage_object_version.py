def _versions(versions):
    if not isinstance(versions,(tuple,list)) or len(versions)>10000 or any(type(v) is not int or not 0<=v<2**63 for v in versions) or len(set(versions))!=len(versions):
        raise ValueError("Invalid versions")
    return tuple(sorted(versions))

def latest_version(versions):
    return max(_versions(versions),default=None)

def oldest_version(versions):
    return min(_versions(versions),default=None)

def next_version(versions):
    latest=latest_version(versions)
    if latest==2**63-1:
        raise ValueError("Version exhausted")
    return 0 if latest is None else latest+1

def retained_versions(versions,keep):
    if type(keep) is not int or keep<0:
        raise ValueError("Invalid retention")
    items=_versions(versions)
    return items[-keep:] if keep else ()

def expired_versions(versions,keep):
    retained=set(retained_versions(versions,keep))
    return tuple(v for v in _versions(versions) if v not in retained)
