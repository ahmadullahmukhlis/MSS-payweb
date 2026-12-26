"""Bounded JSON admission before FastAPI parses account request bodies."""
from fastapi import HTTPException
from starlette.responses import JSONResponse
from .fortify import AccountRoute
from .http_json_body_strict import strict_json_object,validate_json_limit,validate_json_complexity

def strict_account_json_route(*,max_bytes=65536,max_depth=32,max_nodes=4096):
    validate_json_limit(max_bytes)
    validate_json_complexity(max_depth,max_nodes)
    class StrictAccountJSONRoute(AccountRoute):
        def get_route_handler(self):
            original=super().get_route_handler()
            async def handle(request):
                if request.method in ("POST","PUT","PATCH"):
                    try:
                        await strict_json_object(request,max_bytes=max_bytes,max_depth=max_depth,max_nodes=max_nodes)
                    except HTTPException as exc:
                        headers={k:v for k,v in (exc.headers or {}).items() if k.lower()!="cache-control"}
                        headers["Cache-Control"]="private, no-store"
                        return JSONResponse({"detail":exc.detail},status_code=exc.status_code,headers=headers)
                return await original(request)
            return handle
    return StrictAccountJSONRoute
