from starlette.responses import PlainTextResponse
class IdentityEncodingOnly:
    def __init__(self,app,*,require_explicit=False):
        if type(require_explicit) is not bool:raise ValueError("Invalid encoding policy")
        self.app,self.require_explicit=app,require_explicit
    async def __call__(self,scope,receive,send):
        if scope["type"]=="http":
            values=[v for k,v in scope.get("headers",[]) if k.lower()==b"content-encoding"]
            invalid=any(len(v)>128 or any(c<32 and c!=9 or c==127 for c in v) for v in values)
            normalized=[v.strip(b" "+bytes([9])).lower() for v in values]
            if invalid or (not values and self.require_explicit) or (values and normalized!=[b"identity"]):
                return await PlainTextResponse("Unsupported content encoding",status_code=415,headers={"Cache-Control":"no-store"})(scope,receive,send)
        await self.app(scope,receive,send)
