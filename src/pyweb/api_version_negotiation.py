import re

def negotiate_version(value, supported, *, default):
    versions=tuple(supported)
    if not versions or any(not isinstance(v,str) or not re.fullmatch(r"v[1-9][0-9]{0,5}",v) for v in versions) or default not in versions:
        raise ValueError("Invalid supported versions")
    if value is None: return default
    if not isinstance(value,str) or value not in versions:
        raise ValueError("Unsupported API version")
    return value
