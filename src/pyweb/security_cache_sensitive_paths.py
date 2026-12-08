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
