from starlette.responses import JSONResponse

class RequestSizeLimit:
    def __init__(self,app,*,max_bytes=1048576):
        if type(max_bytes) is not int or not 1<=max_bytes<=67108864:
            raise ValueError("Invalid request size")
        self.app,self.max_bytes=app,max_bytes
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":
            return await self.app(scope,receive,send)
        parts=[]
        total=0
        while True:
            message=await receive()
            if message["type"]=="http.disconnect": return
            if message["type"]!="http.request": continue
            body=message.get("body",b"")
            total+=len(body)
            if total>self.max_bytes:
                await JSONResponse({"detail":"Request body too large"},status_code=413)(scope,receive,send)
                return
            parts.append(body)
            if not message.get("more_body",False): break
        consumed=False
        async def replay():
            nonlocal consumed
            if not consumed:
                consumed=True
                return {"type":"http.request","body":b"".join(parts),"more_body":False}
            return await receive()
        await self.app(scope,replay,send)
