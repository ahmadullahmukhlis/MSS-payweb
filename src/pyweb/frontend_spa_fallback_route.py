from fastapi import APIRouter,HTTPException
from starlette.responses import HTMLResponse
from pathlib import PurePosixPath
def spa_router(html,*,prefix="/app"):
    if not isinstance(html,str) or not html or not prefix.startswith("/") or prefix=="/" or prefix.endswith("/") or "{" in prefix or "}" in prefix:raise ValueError("Invalid SPA configuration")
    router=APIRouter(prefix=prefix,include_in_schema=False)
    @router.get("")
    @router.get("/{path:path}")
    def page(path:str=""):
        if any(part.startswith(".") or "." in part for part in PurePosixPath(path).parts) or "\\" in path:raise HTTPException(404,"Not found")
        return HTMLResponse(html,headers={"Cache-Control":"no-cache","X-Content-Type-Options":"nosniff"})
    return router
