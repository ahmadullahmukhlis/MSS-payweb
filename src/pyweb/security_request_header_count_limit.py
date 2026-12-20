from starlette.responses import PlainTextResponse
class HeaderBudget:
    def __init__(self,app,*,max_count=100,max_bytes=32768,max_field_bytes=None):
        if type(max_count) is not int or not 1<=max_count<=10000 or type(max_bytes) is not int or not 1<=max_bytes<=16777216 or (max_field_bytes is not None and (type(max_field_bytes) is not int or not 1<=max_field_bytes<=max_bytes)):raise ValueError("Invalid header budget")
        self.app,self.max_count,self.max_bytes,self.max_field_bytes=app,max_count,max_bytes,max_field_bytes
    async def __call__(self,scope,receive,send):
        if scope["type"]=="http":
            headers=scope.get("headers",[])
            if len(headers)>self.max_count or sum(len(k)+len(v)+4 for k,v in headers)>self.max_bytes or (self.max_field_bytes is not None and any(len(k)+len(v)+4>self.max_field_bytes for k,v in headers)):
                return await PlainTextResponse("Request headers too large",status_code=431,headers={"Cache-Control":"no-store"})(scope,receive,send)
        await self.app(scope,receive,send)
