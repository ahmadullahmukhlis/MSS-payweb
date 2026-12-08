from fastapi import Request
from starlette.responses import Response

def register_head(router,path,metadata,*,name,dependencies=None):
    if not callable(metadata):raise TypeError("Metadata callback required")
    async def endpoint(request:Request):
        result=metadata(request)
        from inspect import isawaitable
        if isawaitable(result):result=await result
        size=result["size"]
        if type(size) is not int or size<0:raise ValueError("Invalid representation size")
        return Response(status_code=200,headers={"Content-Length":str(size)},media_type=result.get("media_type","application/octet-stream"))
    router.add_api_route(path,endpoint,methods=["HEAD"],name=name,dependencies=dependencies or [])
    return router
