from starlette.responses import PlainTextResponse
class RejectMethodOverride:
    def __init__(self,app):self.app=app
    async def __call__(self,scope,receive,send):
        if scope["type"]=="http":
            forbidden={b"x-http-method-override",b"x-method-override",b"x-http-method"}
            if any(key.lower() in forbidden for key,value in scope.get("headers",[])):
                return await PlainTextResponse("Method override not supported",status_code=400,headers={"Cache-Control":"no-store"})(scope,receive,send)
        await self.app(scope,receive,send)
