from starlette.responses import PlainTextResponse
class IdentityEncodingOnly:
    def __init__(self,app):self.app=app
    async def __call__(self,scope,receive,send):
        if scope["type"]=="http":
            values=[v.strip().lower() for k,v in scope.get("headers",[]) if k.lower()==b"content-encoding"]
            if values and values!=[b"identity"]:
                return await PlainTextResponse("Unsupported content encoding",status_code=415,headers={"Cache-Control":"no-store"})(scope,receive,send)
        await self.app(scope,receive,send)
