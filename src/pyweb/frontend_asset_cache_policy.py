import re
from collections.abc import Mapping

class AssetCachePolicy:
    def __init__(self,app,*,prefix="/assets/",max_age=31536000):
        validate_asset_prefix(prefix);immutable_header(max_age)
        self.app,self.prefix,self.max_age=app,prefix,max_age
    async def __call__(self,scope,receive,send):
        path=scope.get("path","")
        try:
            validate_asset_path(path,prefix=self.prefix)
        except ValueError:
            return await self.app(scope,receive,send)
        eligible=request_eligible(scope,{path})
        async def wrapped(message):
            await send(rewrite_asset_start(message,max_age=self.max_age))
        await self.app(scope,receive,wrapped if eligible else send)

def validate_asset_prefix(prefix):
    if not isinstance(prefix,str) or not re.fullmatch(r"/(?:[A-Za-z0-9_-]+/)+",prefix):raise ValueError("Invalid asset prefix")
    return prefix

def validate_asset_path(path,*,prefix="/assets/"):
    validate_asset_prefix(prefix)
    if not isinstance(path,str) or not path.startswith(prefix) or len(path)>1024 or not re.fullmatch(r"/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_.-]+-[A-Za-z0-9_-]{8,64}\.[A-Za-z0-9]+",path) or any(part in (".","..") for part in path.split("/")):raise ValueError("Invalid immutable asset path")
    return path

def asset_allowlist(paths,*,prefix="/assets/"):
    from itertools import islice
    if isinstance(paths,(str,bytes,Mapping)):raise ValueError("Expected paths")
    try:rows=tuple(islice(iter(paths),10001))
    except TypeError:raise ValueError("Expected paths") from None
    if not rows or len(rows)>10000:raise ValueError("Invalid asset inventory")
    return frozenset(validate_asset_path(p,prefix=prefix) for p in rows)

def request_eligible(scope,paths):
    if scope.get("type")!="http" or scope.get("method") not in ("GET","HEAD") or scope.get("path") not in paths:return False
    if scope.get("query_string",b""):return False
    return not any(k.lower() in (b"authorization",b"cookie",b"range",b"proxy-authorization") or k.lower()==b"cache-control" and b"no-store" in v.lower() for k,v in scope.get("headers",[]))

def response_eligible(message):
    if message.get("type")!="http.response.start" or message.get("status")!=200:return False
    for key,value in message.get("headers",[]):
        key=key.lower()
        if key in (b"cache-control",b"set-cookie",b"vary",b"content-range",b"www-authenticate",b"pragma",b"expires",b"surrogate-control",b"cdn-cache-control",b"content-disposition",b"proxy-authenticate"):return False
        if key==b"content-type" and value.split(b";",1)[0].strip().lower() in (b"text/html",b"text/event-stream",b"application/xhtml+xml"):return False
    return True

def immutable_header(max_age=31536000):
    if type(max_age) is not int or not 1<=max_age<=31536000:raise ValueError("Invalid lifetime")
    return b"cache-control",f"public, max-age={max_age}, immutable".encode()

def rewrite_asset_start(message,*,max_age=31536000):
    header=immutable_header(max_age)
    if not response_eligible(message):return message
    return {**message,"headers":[*message.get("headers",[]),header]}

class ManifestAssetCachePolicy:
    def __init__(self,app,*,paths,prefix="/assets/",max_age=31536000):
        self.app=app;self.paths=asset_allowlist(paths,prefix=prefix);immutable_header(max_age);self.max_age=max_age
    async def __call__(self,scope,receive,send):
        if not request_eligible(scope,self.paths):return await self.app(scope,receive,send)
        async def wrapped(message):
            await send(rewrite_asset_start(message,max_age=self.max_age))
        return await self.app(scope,receive,wrapped)

def install_manifest_cache(app,*,paths,prefix="/assets/",max_age=31536000):
    paths=asset_allowlist(paths,prefix=prefix);immutable_header(max_age)
    app.add_middleware(ManifestAssetCachePolicy,paths=paths,prefix=prefix,max_age=max_age)
    return app

def asset_changes(previous,current,*,prefix="/assets/"):
    a,b=(asset_allowlist(rows,prefix=prefix) for rows in (previous,current))
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}

def asset_manifest_count(paths,**options):
    return len(asset_allowlist(paths,**options))

def asset_manifest_names(paths,**options):
    return tuple(sorted(asset_allowlist(paths,**options)))

def asset_manifest_extensions(paths,**options):
    from collections import Counter
    from pathlib import PurePosixPath
    return dict(Counter(PurePosixPath(p).suffix for p in asset_manifest_names(paths,**options)))

def asset_manifest_digest(paths,**options):
    import hashlib,json
    return hashlib.sha256(json.dumps(asset_manifest_names(paths,**options),separators=(',',':')).encode()).hexdigest()

def asset_manifest_missing(paths,required,**options):
    actual=asset_allowlist(paths,**options);wanted=asset_allowlist(required,**options)
    return tuple(sorted(wanted-actual))

def asset_manifest_require(paths,required,**options):
    actual=asset_allowlist(paths,**options);wanted=asset_allowlist(required,**options)
    if not wanted<=actual:raise ValueError("Required asset missing")
    return tuple(sorted(actual))

def asset_request_report(scope,paths,**options):
    allowed=asset_allowlist(paths,**options)
    return {'listed':scope.get('path') in allowed,'eligible':request_eligible(scope,allowed)}

def asset_response_report(message):
    return {'eligible':response_eligible(message),'status':message.get('status')}

def asset_cache_preview(scope,message,paths,*,prefix='/assets/',max_age=31536000):
    immutable_header(max_age);allowed=asset_allowlist(paths,prefix=prefix)
    return rewrite_asset_start(message,max_age=max_age) if request_eligible(scope,allowed) else message

def asset_require_unchanged(previous,current,**options):
    changes=asset_changes(previous,current,**options)
    if changes['added'] or changes['removed']: raise ValueError('Asset manifest changed')
    return True
