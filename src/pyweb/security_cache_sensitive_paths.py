class SensitiveCachePolicy:
    def __init__(self,app,*,paths):
        self.app=app
        self.paths=tuple(paths)
        if any(not p.startswith("/") or p=="/" or p.endswith("/") for p in self.paths):raise ValueError("Invalid path prefix")
    async def __call__(self,scope,receive,send):
        path=scope.get("path","")
        if scope["type"]!="http" or not any(path==p or path.startswith(p+"/") for p in self.paths):
            return await self.app(scope,receive,send)
        async def wrapped(message):
            if message["type"]=="http.response.start":
                headers=[(k,v) for k,v in message.get("headers",[]) if k.lower()!=b"cache-control"]
                message={**message,"headers":headers+[(b"cache-control",b"private, no-store")]}
            await send(message)
        await self.app(scope,receive,wrapped)

def validate_prefix(path):
    if not isinstance(path,str) or not 2<=len(path)<=1024 or not path.startswith("/") or any(c in path for c in ("?","#","\\","%")) or any(ord(c)<=32 or ord(c)==127 for c in path) or any(p in ("",".","..") for p in path[1:].split("/")):
        raise ValueError("Invalid path prefix")
    return path

def normalize_prefixes(paths):
    if not isinstance(paths,(list,tuple)) or not 1<=len(paths)<=100:
        raise ValueError("Invalid path selection")
    return tuple(sorted(set(validate_prefix(p) for p in paths)))

def matching_prefixes(path,paths):
    return tuple(p for p in normalize_prefixes(paths) if path==p or path.startswith(p+"/"))

def is_sensitive(path,paths):
    return bool(matching_prefixes(path,paths))

def private_headers(headers):
    remove={b"cache-control",b"expires",b"etag",b"last-modified",b"surrogate-control",b"cdn-cache-control"}
    return [(k,v) for k,v in headers if k.lower() not in remove]+[(b"cache-control",b"private, no-store")]

def protect_start(message):
    if message.get("type")!="http.response.start":
        return message
    return {**message,"headers":private_headers(message.get("headers",[]))}

def cache_report(headers):
    headers=list(headers)
    values=[v.strip().lower() for k,v in headers if k.lower()==b"cache-control"]
    prohibited={b"expires",b"etag",b"last-modified",b"surrogate-control",b"cdn-cache-control"}
    return {"private_no_store":values==[b"private, no-store"],"other_cache_headers":tuple(sorted({k.lower() for k,v in headers if k.lower() in prohibited}))}

def require_private_headers(headers):
    report=cache_report(headers)
    if not report["private_no_store"] or report["other_cache_headers"]:
        raise AssertionError("Private cache policy failed")
    return report

class StrictSensitiveCachePolicy:
    def __init__(self,app,*,paths):
        self.app=app;self.paths=normalize_prefixes(paths)
    async def __call__(self,scope,receive,send):
        if scope.get("type")!="http" or not is_sensitive(scope.get("path",""),self.paths):
            return await self.app(scope,receive,send)
        async def wrapped(message):
            await send(protect_start(message))
        return await self.app(scope,receive,wrapped)

def install_private_cache(app,paths):
    app.add_middleware(StrictSensitiveCachePolicy,paths=normalize_prefixes(paths))
    return app
