from starlette.responses import PlainTextResponse
class RequireHTTPS:
    def __init__(self,app,*,exempt_paths=()):
        self.app=app
        self.exempt=frozenset(exempt_paths)
        if any(not isinstance(p,str) or not p.startswith("/") for p in self.exempt):raise ValueError("Invalid exempt path")
    async def __call__(self,scope,receive,send):
        if scope["type"]=="http" and scope.get("scheme")!="https" and scope.get("path") not in self.exempt:
            return await PlainTextResponse("HTTPS required",status_code=400,headers={"Cache-Control":"no-store"})(scope,receive,send)
        await self.app(scope,receive,send)
