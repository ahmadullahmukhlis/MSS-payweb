from .core import ServiceProvider

class ResponseHardening:
    def __init__(self,app,*,hsts=False):
        self.app,self.hsts=app,hsts
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":return await self.app(scope,receive,send)
        async def secured(message):
            if message["type"]=="http.response.start":
                headers=list(message.get("headers",[]))
                existing={key.lower() for key,_ in headers}
                defaults={b"x-content-type-options":b"nosniff",b"referrer-policy":b"strict-origin-when-cross-origin",b"x-frame-options":b"DENY",b"permissions-policy":b"camera=(), microphone=(), geolocation=()"}
                if self.hsts:defaults[b"strict-transport-security"]=b"max-age=31536000"
                headers.extend((key,value) for key,value in defaults.items() if key not in existing)
                message={**message,"headers":headers}
            await send(message)
        await self.app(scope,receive,secured)

class ResponseSecurityProvider(ServiceProvider):
    def __init__(self,*,hsts=False):self.hsts=hsts
    def boot(self,app):app.add_middleware(ResponseHardening,hsts=self.hsts)
