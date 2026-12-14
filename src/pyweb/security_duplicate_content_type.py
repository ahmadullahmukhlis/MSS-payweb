from starlette.responses import PlainTextResponse
class UniqueContentType:
    def __init__(self,app):self.app=app
    async def __call__(self,scope,receive,send):
        if scope["type"]=="http":
            values=[v for k,v in scope.get("headers",[]) if k.lower()==b"content-type"]
            if len(values)>1 or any(not v.strip() for v in values):
                return await PlainTextResponse("Invalid Content-Type",status_code=400)(scope,receive,send)
        await self.app(scope,receive,send)
