import re
class AssetCachePolicy:
    def __init__(self,app,*,prefix="/assets/"):
        if not prefix.startswith("/") or not prefix.endswith("/") or prefix=="/":raise ValueError("Invalid prefix")
        self.app,self.prefix=app,prefix
    async def __call__(self,scope,receive,send):
        path=scope.get("path","")
        eligible=scope["type"]=="http" and scope.get("method") in ("GET","HEAD") and path.startswith(self.prefix) and re.search(r"-[A-Za-z0-9_-]{8,64}\.[A-Za-z0-9]+$",path)
        async def wrapped(message):
            if message["type"]=="http.response.start" and message["status"]==200:
                headers=list(message.get("headers",[]))
                if not any(k.lower() in (b"cache-control",b"set-cookie") for k,v in headers):
                    message={**message,"headers":headers+[(b"cache-control",b"public, max-age=31536000, immutable")]}
            await send(message)
        await self.app(scope,receive,wrapped if eligible else send)
