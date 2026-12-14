from starlette.responses import PlainTextResponse
class HeaderBudget:
    def __init__(self,app,*,max_count=100,max_bytes=32768):
        if type(max_count) is not int or max_count<1 or type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid header budget")
        self.app,self.max_count,self.max_bytes=app,max_count,max_bytes
    async def __call__(self,scope,receive,send):
        if scope["type"]=="http":
            headers=scope.get("headers",[])
            if len(headers)>self.max_count or sum(len(k)+len(v)+4 for k,v in headers)>self.max_bytes:
                return await PlainTextResponse("Request headers too large",status_code=431,headers={"Cache-Control":"no-store"})(scope,receive,send)
        await self.app(scope,receive,send)
