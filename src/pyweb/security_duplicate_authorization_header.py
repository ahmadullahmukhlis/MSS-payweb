from starlette.responses import PlainTextResponse
class UniqueAuthorization:
    def __init__(self,app,*,max_bytes=8192):
        if type(max_bytes) is not int or not 1<=max_bytes<=65536:raise ValueError("Invalid authorization budget")
        self.app,self.max_bytes=app,max_bytes
    async def __call__(self,scope,receive,send):
        if scope["type"]=="http":
            values=[v for k,v in scope.get("headers",[]) if k.lower()==b"authorization"]
            if len(values)>1 or any(not v.strip() or b"," in v or len(v)>self.max_bytes or any(c<32 or c==127 for c in v) for v in values):
                return await PlainTextResponse("Invalid authorization header",status_code=400,headers={"Cache-Control":"no-store"})(scope,receive,send)
        await self.app(scope,receive,send)
