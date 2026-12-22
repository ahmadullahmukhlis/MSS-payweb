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

def version_lifecycle_policy(version,*,deprecated_at=None,sunset=None,replacement=None):
    if type(version) is not int or not 1<=version<=999:raise ValueError("Invalid version")
    def aware(value):
        if value is None:return None
        if not isinstance(value,datetime) or value.utcoffset() is None:raise ValueError("Aware datetime required")
        return value.astimezone(timezone.utc)
    deprecated_at,sunset=aware(deprecated_at),aware(sunset)
    if deprecated_at is not None and sunset is not None and deprecated_at>sunset:raise ValueError("Invalid retirement order")
    if replacement is not None and (type(replacement) is not int or not version<replacement<=999):raise ValueError("Invalid replacement")
    return {"version":version,"deprecated_at":deprecated_at,"sunset":sunset,"replacement":replacement}

def version_lifecycle_registry(policies):
    if not isinstance(policies,(list,tuple)) or len(policies)>999:raise ValueError("Invalid policies")
    rows=[version_lifecycle_policy(**p) for p in policies]
    registry={p["version"]:p for p in rows}
    if len(registry)!=len(rows):raise ValueError("Duplicate policy")
    return registry

def _version_lifecycle_state_deprecation(policy,now):
    policy=version_lifecycle_policy(**policy)
    if not isinstance(now,datetime) or now.utcoffset() is None:raise ValueError("Aware clock required")
    if policy["sunset"] is not None and now>=policy["sunset"]:return "retired"
    if policy["deprecated_at"] is not None and now>=policy["deprecated_at"]:return "deprecated"
    return "active"

def _version_lifecycle_headers_deprecation(policy,now,*,prefix="/api"):
    if not isinstance(prefix,str) or not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)+",prefix):raise ValueError("Invalid prefix")
    policy=version_lifecycle_policy(**policy);state=version_lifecycle_state(policy,now)
    headers={}
    if state in ("deprecated","retired") and policy["deprecated_at"] is not None:headers["Deprecation"]="@"+str(int(policy["deprecated_at"].timestamp()))
    if policy["sunset"] is not None:headers["Sunset"]=format_datetime(policy["sunset"],usegmt=True)
    if policy["replacement"] is not None:headers["Link"]='<'+prefix+'/v'+str(policy["replacement"])+'>; rel="successor-version"'
    return headers

def version_lifecycle_path(path,prefix="/api"):
    if not isinstance(prefix,str) or not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)+",prefix):raise ValueError("Invalid prefix")
    if not isinstance(path,str):return None
    match=re.match(re.escape(prefix)+r"/v([1-9][0-9]{0,2})(?:/|$)",path)
    return int(match.group(1)) if match else None

def _version_lifecycle_report_deprecation(policies,now):
    return {version:version_lifecycle_state(policy,now) for version,policy in version_lifecycle_registry(policies).items()}

def version_lifecycle_middleware(app,policies,*,prefix="/api",clock=None):
    from starlette.datastructures import MutableHeaders
    from starlette.responses import JSONResponse
    registry=version_lifecycle_registry(policies);version_lifecycle_path("",prefix)
    clock=clock or (lambda:datetime.now(timezone.utc))
    async def middleware(scope,receive,send):
        if scope.get("type")!="http":return await app(scope,receive,send)
        policy=registry.get(version_lifecycle_path(scope.get("path"),prefix))
        if policy is None:return await app(scope,receive,send)
        now=clock();headers=version_lifecycle_headers(policy,now,prefix=prefix)
        if version_lifecycle_state(policy,now)=="retired":
            return await JSONResponse({"detail":"API version retired"},status_code=410,headers={**headers,"Cache-Control":"no-store"})(scope,receive,send)
        async def wrapped(message):
            if message["type"]=="http.response.start":
                message=dict(message);message["headers"]=list(message.get("headers",[]));out=MutableHeaders(scope=message)
                for key,value in headers.items():
                    if key=="Link":out.append(key,value)
                    else:out[key]=value
            await send(message)
        return await app(scope,receive,wrapped)
    return middleware

def version_lifecycle_install(api,policies,*,clock=None):
    registry=version_lifecycle_registry(policies)
    if not registry.keys()<=api.versions:raise ValueError("Unregistered API version")
    if getattr(api.app.state,"version_lifecycle_installed",False):raise ValueError("Already installed")
    api.app.add_middleware(version_lifecycle_middleware,policies=tuple(registry.values()),prefix=api.prefix,clock=clock)
    api.app.state.version_lifecycle_installed=True

def version_lifecycle_active(policies,now):
    return tuple(k for k,v in version_lifecycle_report(policies,now).items() if v=="active")

def version_lifecycle_require_supported(policy,now):
    if version_lifecycle_state(policy,now)=="retired":
        from fastapi import HTTPException
        raise HTTPException(410,"API version retired")
    return policy["version"]

def version_lifecycle(version,*,introduced,sunset=None,replacement=None):
    if type(version) is not int or not 1<=version<=999 or not isinstance(introduced,datetime) or introduced.utcoffset() is None or sunset is not None and (not isinstance(sunset,datetime) or sunset.utcoffset() is None or sunset<=introduced) or replacement is not None and (type(replacement) is not int or replacement<=version or replacement>999):raise ValueError("Invalid version lifecycle")
    return {"version":version,"introduced":introduced,"sunset":sunset,"replacement":replacement}

def version_lifecycle_state_introduced(policy,now):
    policy=version_lifecycle(**policy)
    if not isinstance(now,datetime) or now.utcoffset() is None:raise ValueError("Aware clock required")
    return "planned" if now<policy["introduced"] else "retired" if policy["sunset"] is not None and now>=policy["sunset"] else "active"

def version_lifecycle_headers_introduced(policy,prefix='/api'):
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
    return tuple(sorted(k for k,v in version_lifecycle_catalog(policies).items() if version_lifecycle_state_introduced(v,now)=="active"))

def version_lifecycle_require(policies,version,now):
    from fastapi import HTTPException
    row=version_lifecycle_catalog(policies).get(version)
    if row is None or version_lifecycle_state_introduced(row,now)=="planned":raise HTTPException(404,"Unknown API version")
    if version_lifecycle_state_introduced(row,now)=="retired":raise HTTPException(410,"API version retired",headers=version_lifecycle_headers_introduced(row))
    return row

def version_lifecycle_report_introduced(policies,now):
    return {k:{"state":version_lifecycle_state_introduced(v,now),"headers":version_lifecycle_headers_introduced(v)} for k,v in version_lifecycle_catalog(policies).items()}

def version_lifecycle_include(api,router,policy):
    policy=version_lifecycle(**policy)
    api.include(policy["version"],router,sunset=policy["sunset"])
    return version_lifecycle_headers_introduced(policy,api.prefix)

def version_lifecycle_dependency(policies,version,clock):
    from fastapi import Response
    version_lifecycle_catalog(policies)
    def dependency(response:Response):
        row=version_lifecycle_require(policies,version,clock())
        for k,v in version_lifecycle_headers_introduced(row).items():response.headers[k]=v
        return version
    return dependency

def version_lifecycle_latest(policies,now):
    return max(version_lifecycle_available(policies,now),default=None)

def version_lifecycle_state(policy,now):
    if "introduced" in policy:
        return version_lifecycle_state_introduced(policy,now)
    return _version_lifecycle_state_deprecation(policy,now)

def version_lifecycle_headers(policy,now=None,*,prefix="/api"):
    if "introduced" in policy:
        if isinstance(now,str):prefix=now
        return version_lifecycle_headers_introduced(policy,prefix)
    return _version_lifecycle_headers_deprecation(policy,now,prefix=prefix)

def version_lifecycle_report(policies,now):
    if isinstance(policies,(list,tuple)) and policies and "introduced" in policies[0]:
        return version_lifecycle_report_introduced(policies,now)
    return _version_lifecycle_report_deprecation(policies,now)
