from starlette.responses import JSONResponse

class RequestSizeLimit:
    def __init__(self,app,*,max_bytes=1048576,max_chunks=4096):
        if not callable(app) or type(max_bytes) is not int or not 1<=max_bytes<=67108864 or type(max_chunks) is not int or not 1<=max_chunks<=65536:
            raise ValueError("Invalid request size policy")
        self.app,self.max_bytes,self.max_chunks=app,max_bytes,max_chunks
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":
            return await self.app(scope,receive,send)
        async def reject(status,detail):
            await JSONResponse({"detail":detail},status_code=status)(scope,receive,send)
        lengths=[v for k,v in scope.get("headers",[]) if k.lower()==b"content-length"]
        if len(lengths)>1 or (lengths and (not lengths[0].isdigit() or len(lengths[0])>20)):
            return await reject(400,"Invalid Content-Length")
        declared=int(lengths[0]) if lengths else None
        if declared is not None and declared>self.max_bytes:
            return await reject(413,"Request body too large")
        parts=[];total=count=0
        while True:
            message=await receive()
            if message["type"]=="http.disconnect":return
            if message["type"]!="http.request":return await reject(400,"Invalid request event")
            body=message.get("body",b"")
            if not isinstance(body,bytes):return await reject(400,"Invalid request body")
            count+=1;total+=len(body)
            if total>self.max_bytes or count>self.max_chunks:return await reject(413,"Request body too large")
            parts.append(body)
            if not message.get("more_body",False):break
        if declared is not None and total!=declared:return await reject(400,"Content-Length mismatch")
        consumed=False
        async def replay():
            nonlocal consumed
            if not consumed:
                consumed=True
                return {"type":"http.request","body":b"".join(parts),"more_body":False}
            return await receive()
        await self.app(scope,replay,send)
