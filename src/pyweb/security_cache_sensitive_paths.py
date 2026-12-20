from itertools import islice

class SensitiveCachePolicy:
    def __init__(self,app,*,paths,clear_validators=False):
        if isinstance(paths,(str,bytes)) or type(clear_validators) is not bool:raise ValueError("Invalid cache policy")
        raw=tuple(islice(paths,257))
        if len(raw)>256 or any(not isinstance(p,str) or not 2<=len(p)<=2048 or not p.startswith("/") or p.startswith("//") or p.endswith("/") or any(ord(c)<33 or ord(c)==127 or c in "?#" or c==chr(92) for c in p) for p in raw):raise ValueError("Invalid path prefix")
        self.app=app
        self.paths=tuple(dict.fromkeys(raw))
        self.remove={b"cache-control",b"age",b"surrogate-control",b"cdn-cache-control",b"expires",b"pragma"}
        if clear_validators:self.remove.update({b"etag",b"last-modified"})
    async def __call__(self,scope,receive,send):
        path=scope.get("path","")
        if scope["type"]!="http" or not any(path==p or path.startswith(p+"/") for p in self.paths):
            return await self.app(scope,receive,send)
        async def wrapped(message):
            if message["type"]=="http.response.start":
                headers=[(k,v) for k,v in message.get("headers",[]) if k.lower() not in self.remove]
                message={**message,"headers":headers+[(b"cache-control",b"private, no-store"),(b"pragma",b"no-cache")]}
            await send(message)
        await self.app(scope,receive,wrapped)
