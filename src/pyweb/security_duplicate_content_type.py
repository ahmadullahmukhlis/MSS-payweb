from starlette.responses import PlainTextResponse
class UniqueContentType:
    def __init__(self,app,*,max_bytes=4096):
        if type(max_bytes) is not int or not 1<=max_bytes<=65536:raise ValueError("Invalid Content-Type budget")
        self.app,self.max_bytes=app,max_bytes
    async def __call__(self,scope,receive,send):
        if scope["type"]=="http":
            values=[v for k,v in scope.get("headers",[]) if k.lower()==b"content-type"]
            if len(values)>1 or any(not v.strip() or len(v)>self.max_bytes or any(c<32 and c!=9 or c==127 for c in v) for v in values):
                return await PlainTextResponse("Invalid Content-Type",status_code=400,headers={"Cache-Control":"no-store"})(scope,receive,send)
        await self.app(scope,receive,send)
