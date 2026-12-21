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

def version_number(value):
    negotiate_version(value,[value],default=value)
    return int(value[1:])

def sorted_versions(supported):
    from itertools import islice
    if isinstance(supported,(str,bytes)): raise ValueError("Expected versions")
    values=tuple(islice(supported,101))
    if not values: raise ValueError("Missing versions")
    negotiate_version(None,values,default=values[0])
    return tuple(sorted(values,key=version_number))

def oldest_version(supported):
    return sorted_versions(supported)[0]

def next_version(value,supported):
    versions=sorted_versions(supported)
    index=versions.index(negotiate_version(value,versions,default=versions[0]))
    return versions[index+1] if index+1<len(versions) else None

def previous_version(value,supported):
    versions=sorted_versions(supported)
    index=versions.index(negotiate_version(value,versions,default=versions[0]))
    return versions[index-1] if index else None

def version_changes(before,after):
    a,b=sorted_versions(before),sorted_versions(after)
    return {"added":tuple(v for v in b if v not in a),"removed":tuple(v for v in a if v not in b)}

def version_from_headers(values,supported,*,default):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError("Expected headers")
    rows=tuple(islice(values,2))
    if len(rows)>1: raise ValueError("Ambiguous version")
    return negotiate_version(rows[0] if rows else None,supported,default=default)

def version_report(value,supported,*,default,deprecated=()):
    versions=sorted_versions(supported)
    from itertools import islice
    if isinstance(deprecated,(str,bytes)): raise ValueError("Expected deprecated versions")
    retired=tuple(islice(deprecated,101))
    if len(retired)>100 or any(v not in versions for v in retired): raise ValueError("Invalid deprecation inventory")
    selected=negotiate_version(value,versions,default=default)
    return {"selected":selected,"latest":versions[-1],"deprecated":selected in retired}

def version_dependency(supported,*,default):
    from fastapi import Request,HTTPException
    versions=sorted_versions(supported)
    negotiate_version(None,versions,default=default)
    def dependency(request:Request):
        try: return version_from_headers(request.headers.getlist("X-API-Version"),versions,default=default)
        except ValueError: raise HTTPException(400,"Unsupported or ambiguous API version") from None
    return dependency

def apply_version_header(response,value,supported,*,default):
    selected=negotiate_version(value,supported,default=default)
    from .header_vary import merge_vary
    response.headers["X-API-Version"]=selected
    response.headers["Vary"]=merge_vary(response.headers.get("Vary",""),"X-API-Version")
    return response
