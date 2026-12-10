from starlette.responses import PlainTextResponse
class UniqueAuthorization:
    def __init__(self,app):self.app=app
    async def __call__(self,scope,receive,send):
        if scope["type"]=="http":
            values=[v for k,v in scope.get("headers",[]) if k.lower()==b"authorization"]
            if len(values)>1 or any(not v.strip() or b"," in v for v in values):
                return await PlainTextResponse("Invalid authorization header",status_code=400,headers={"Cache-Control":"no-store"})(scope,receive,send)
        await self.app(scope,receive,send)
