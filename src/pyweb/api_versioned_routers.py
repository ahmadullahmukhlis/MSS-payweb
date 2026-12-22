from datetime import datetime,timezone
from fastapi import APIRouter
from email.utils import format_datetime
import re

class VersionedAPI:
    def __init__(self,app,*,prefix="/api"):
        if not isinstance(prefix,str) or len(prefix)>256 or not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)+",prefix):raise ValueError("Invalid prefix")
        self.app,self.prefix,self.versions=app,prefix,set()
    def include(self,version,router,*,sunset=None):
        if type(version) is not int or not 1<=version<=999 or version in self.versions:raise ValueError("Invalid or duplicate API version")
        if not isinstance(router,APIRouter):raise TypeError("APIRouter required")
        value=None
        if sunset is not None:
            if not isinstance(sunset,datetime) or sunset.utcoffset() is None:raise ValueError("Expected timezone-aware sunset")
            value=format_datetime(sunset.astimezone(timezone.utc),usegmt=True)
        self.app.include_router(router,prefix=f"{self.prefix}/v{version}")
        self.versions.add(version)
        if value is not None:
            registry=getattr(self.app.state,"api_sunsets",{})
            self.app.state.api_sunsets={**registry:f"{self.prefix}/v{version}":value}

def sunset_header(app,path):
    registry=getattr(app.state,"api_sunsets",{})
    for prefix in sorted(registry,key=len,reverse=True):
        if path==prefix or path.startswith(prefix+"/"):return {"Sunset":registry[prefix]}
    return {}

def version_lifecycle(version,*,introduced,sunset=None,replacement=None):
    if type(version) is not int or not 1<=version<=999 or not isinstance(introduced,datetime) or introduced.utcoffset() is None or sunset is not None and (not isinstance(sunset,datetime) or sunset.utcoffset() is None or sunset<=introduced) or replacement is not None and (type(replacement) is not int or replacement<=version or replacement>999):raise ValueError("Invalid version lifecycle")
    return {"version":version,"introduced":introduced,"sunset":sunset,"replacement":replacement}

def version_lifecycle_state(policy,now):
    policy=version_lifecycle(**policy)
    if not isinstance(now,datetime) or now.utcoffset() is None:raise ValueError("Aware clock required")
    return "planned" if now<policy["introduced"] else "retired" if policy["sunset"] is not None and now>=policy["sunset"] else "active"

def version_lifecycle_headers(policy,prefix='/api'):
    policy=version_lifecycle(**policy)
    if not isinstance(prefix,str) or not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)+",prefix):raise ValueError("Invalid prefix")
    result={}
    if policy["sunset"] is not None:result["Sunset"]=format_datetime(policy["sunset"].astimezone(timezone.utc),usegmt=True)
    if policy["replacement"] is not None:result["Link"]=f'<{prefix}/v{policy["replacement"]}>; rel="successor-version"'
    return result

def version_lifecycle_catalog(policies):
    if not isinstance(policies,(tuple,list)) or not 1<=len(policies)<=100:raise ValueError("Invalid catalog")
    rows=[version_lifecycle(**v) for v in policies];result={v["version"]:v for v in rows}
    if len(result)!=len(rows) or any(v["replacement"] is not None and v["replacement"] not in result for v in rows):raise ValueError("Invalid replacement")
    return result

def version_lifecycle_available(policies,now):
    return tuple(sorted(k for k,v in version_lifecycle_catalog(policies).items() if version_lifecycle_state(v,now)=="active"))

def version_lifecycle_require(policies,version,now):
    from fastapi import HTTPException
    row=version_lifecycle_catalog(policies).get(version)
    if row is None or version_lifecycle_state(row,now)=="planned":raise HTTPException(404,"Unknown API version")
    if version_lifecycle_state(row,now)=="retired":raise HTTPException(410,"API version retired",headers=version_lifecycle_headers(row))
    return row

def version_lifecycle_report(policies,now):
    return {k:{"state":version_lifecycle_state(v,now),"headers":version_lifecycle_headers(v)} for k,v in version_lifecycle_catalog(policies).items()}

def version_lifecycle_include(api,router,policy):
    policy=version_lifecycle(**policy)
    api.include(policy["version"],router,sunset=policy["sunset"])
    return version_lifecycle_headers(policy,api.prefix)

def version_lifecycle_dependency(policies,version,clock):
    from fastapi import Response
    version_lifecycle_catalog(policies)
    def dependency(response:Response):
        row=version_lifecycle_require(policies,version,clock())
        for k,v in version_lifecycle_headers(row).items():response.headers[k]=v
        return version
    return dependency

def version_lifecycle_latest(policies,now):
    return max(version_lifecycle_available(policies,now),default=None)
