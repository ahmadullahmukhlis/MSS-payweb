import re

def negotiate_version(value, supported, *, default):
    from itertools import islice
    if isinstance(supported,(str,bytes)):raise ValueError('Expected version inventory')
    versions=tuple(islice(supported,101))
    if len(versions)>100 or len(set(versions))!=len(versions):raise ValueError('Invalid version inventory')
    if not versions or any(not isinstance(v,str) or not re.fullmatch(r"v[1-9][0-9]{0,5}",v) for v in versions) or default not in versions:
        raise ValueError("Invalid supported versions")
    if value is None: return default
    if not isinstance(value,str) or value not in versions:
        raise ValueError("Unsupported API version")
    return value


def latest_version(supported):
    from itertools import islice
    if isinstance(supported,(str,bytes)):raise ValueError("Expected version inventory")
    versions=tuple(islice(supported,101))
    if not versions:raise ValueError("No supported versions")
    negotiate_version(None,versions,default=versions[0])
    return max(versions,key=lambda version:int(version[1:]))
