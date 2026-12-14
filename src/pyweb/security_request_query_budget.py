from starlette.responses import PlainTextResponse
class QueryBudget:
    def __init__(self,app,*,max_bytes=8192,max_fields=100):
        if any(type(v) is not int or v<1 for v in (max_bytes,max_fields)):raise ValueError("Invalid query budget")
        self.app,self.max_bytes,self.max_fields=app,max_bytes,max_fields
    async def __call__(self,scope,receive,send):
        if scope["type"]=="http":
            query=scope.get("query_string",b"")
            if len(query)>self.max_bytes:return await PlainTextResponse("Request URI too long",status_code=414)(scope,receive,send)
            if query and query.count(b"&")+1>self.max_fields:return await PlainTextResponse("Too many query fields",status_code=400)(scope,receive,send)
        await self.app(scope,receive,send)
