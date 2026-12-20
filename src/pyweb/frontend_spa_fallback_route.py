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

def validate_prefix(prefix):
    import re
    if not isinstance(prefix,str) or not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",prefix):raise ValueError("Invalid prefix")
    return prefix

def validate_shell(html,*,max_bytes=1048576):
    if type(max_bytes) is not int or not 1<=max_bytes<=4194304 or not isinstance(html,str) or not html.strip() or len(html.encode())>max_bytes:raise ValueError("Invalid SPA shell")
    return html

def validate_reserved(paths):
    if not isinstance(paths,(list,tuple)) or len(paths)>100:raise ValueError("Invalid reserved paths")
    return tuple(sorted(set(validate_prefix(p) for p in paths)))

def navigation_path(path):
    import re
    if not isinstance(path,str) or len(path)>2048 or (path and not re.fullmatch(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*/?",path)):raise ValueError("Invalid navigation path")
    return "/"+path.rstrip("/")

def navigation_allowed(path,reserved):
    try:path=navigation_path(path)
    except ValueError:return False
    return not any(path==p or path.startswith(p+"/") for p in validate_reserved(reserved))

def accepts_html(value):
    if not isinstance(value,str) or len(value)>8192:return False
    for item in value.split(","):
        media,*params=item.strip().lower().split(";")
        if media.strip()!="text/html":continue
        quality=[p.strip()[2:] for p in params if p.strip().startswith("q=")]
        try:
            if not quality or (len(quality)==1 and 0<float(quality[0])<=1):return True
        except ValueError:pass
    return False

def shell_response(html,*,private=False):
    if type(private) is not bool:raise ValueError("Invalid cache policy")
    return HTMLResponse(validate_shell(html),headers={"Cache-Control":"no-store" if private else "no-cache","X-Content-Type-Options":"nosniff","Vary":"Accept"})

def strict_spa_router(html,*,prefix="/app",reserved=("/api","/assets"),private=False):
    from fastapi import Request
    prefix=validate_prefix(prefix);html=validate_shell(html);reserved=validate_reserved(reserved)
    shell_response(html,private=private)
    router=APIRouter(prefix=prefix,include_in_schema=False)
    @router.get("")
    @router.get("/{path:path}")
    def page(request:Request,path:str=""):
        if not navigation_allowed(path,reserved) or not accepts_html(request.headers.get("accept","")):raise HTTPException(404,"Not found",headers={"Cache-Control":"no-store","Vary":"Accept"})
        return shell_response(html,private=private)
    return router

def navigation_report(paths,*,reserved=("/api","/assets")):
    if not isinstance(paths,(tuple,list)) or len(paths)>1000:raise ValueError("Invalid navigation inventory")
    reserved=validate_reserved(reserved)
    return {"allowed":tuple(p for p in paths if navigation_allowed(p,reserved)),"denied":tuple(p for p in paths if not navigation_allowed(p,reserved))}

def install_spa(app,html,**options):
    prefix=validate_prefix(options.get("prefix","/app"))
    if any(getattr(r,"path",None) in (prefix,prefix+"/{path:path}") for r in app.routes):raise ValueError("SPA route already registered")
    app.include_router(strict_spa_router(html,**options))
    return app
