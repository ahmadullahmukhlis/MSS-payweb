"""SPA navigation admission shared by the legacy and strict installers."""
import re
from fastapi import APIRouter, HTTPException, Request
from starlette.responses import HTMLResponse, Response


def validate_prefix(prefix):
    if not isinstance(prefix,str) or len(prefix)>2048 or not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",prefix):
        raise ValueError("Invalid prefix")
    return prefix


def validate_shell(html,*,max_bytes=1048576):
    if type(max_bytes) is not int or not 1<=max_bytes<=4194304 or not isinstance(html,str) or not html.strip() or len(html.encode())>max_bytes:
        raise ValueError("Invalid SPA shell")
    return html


def validate_reserved(paths):
    if not isinstance(paths,(list,tuple)) or len(paths)>100:raise ValueError("Invalid reserved paths")
    return tuple(sorted(set(validate_prefix(p) for p in paths)))


def navigation_path(path):
    if not isinstance(path,str) or len(path)>2048 or (path and not re.fullmatch(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*/?",path)):
        raise ValueError("Invalid navigation path")
    return "/"+path.rstrip("/")


def navigation_allowed(path,reserved):
    try:path=navigation_path(path)
    except ValueError:return False
    return not any(path==p or path.startswith(p+"/") for p in validate_reserved(reserved))


def accepts_html(value,*,allow_wildcards=False):
    if type(allow_wildcards) is not bool:raise ValueError("Invalid Accept policy")
    if not isinstance(value,str) or len(value)>8192 or any(ord(c)<32 and c!="\t" or ord(c)==127 for c in value):return False
    if not value.strip():return allow_wildcards
    scores={}
    candidates={"text/html":2,"text/*":1,"*/*":0}
    items=value.split(",")
    if len(items)>100:return False
    for item in items:
        media,*params=item.strip().lower().split(";")
        media=media.strip()
        if media not in candidates:continue
        quality=1.0;seen=False;applicable=True
        for param in params:
            key,sep,raw=param.strip().partition("=")
            if not sep:return False
            if key.strip()=="q":
                if seen or not re.fullmatch(r"(?:0(?:\.[0-9]{0,3})?|1(?:\.0{0,3})?)",raw.strip()):return False
                quality=float(raw.strip());seen=True
            elif not seen:
                # A parameterized media range is not the unparameterized HTML shell.
                applicable=False
        if applicable:
            specificity=candidates[media]
            scores[specificity]=min(scores.get(specificity,1.0),quality)
    if 2 in scores:return scores[2]>0
    return allow_wildcards and bool(scores) and scores[max(scores)]>0


def shell_response(html,*,private=False):
    if type(private) is not bool:raise ValueError("Invalid cache policy")
    return HTMLResponse(validate_shell(html),headers={"Cache-Control":"no-store" if private else "no-cache","X-Content-Type-Options":"nosniff","Vary":"Accept"})


def _spa_router(html,*,prefix,reserved,private,allow_wildcards):
    prefix=validate_prefix(prefix);html=validate_shell(html);reserved=validate_reserved(reserved)
    shell_response(html,private=private)
    router=APIRouter(prefix=prefix,include_in_schema=False)
    @router.api_route("",methods=["GET","HEAD"])
    @router.api_route("/{path:path}",methods=["GET","HEAD"])
    def page(request:Request,path:str=""):
        accept=",".join(request.headers.getlist("accept"))
        if not navigation_allowed(path,reserved) or not accepts_html(accept,allow_wildcards=allow_wildcards):
            raise HTTPException(404,"Not found",headers={"Cache-Control":"no-store","Vary":"Accept"})
        response=shell_response(html,private=private)
        if request.method=="HEAD":return Response(headers=dict(response.headers))
        return response
    return router


def spa_router(html,*,prefix="/app",reserved=("/api","/assets"),private=False):
    return _spa_router(html,prefix=prefix,reserved=reserved,private=private,allow_wildcards=True)


def strict_spa_router(html,*,prefix="/app",reserved=("/api","/assets"),private=False):
    return _spa_router(html,prefix=prefix,reserved=reserved,private=private,allow_wildcards=False)


def navigation_report(paths,*,reserved=("/api","/assets")):
    if not isinstance(paths,(tuple,list)) or len(paths)>1000:raise ValueError("Invalid navigation inventory")
    reserved=validate_reserved(reserved)
    return {"allowed":tuple(p for p in paths if navigation_allowed(p,reserved)),"denied":tuple(p for p in paths if not navigation_allowed(p,reserved))}


def install_spa(app,html,**options):
    prefix=validate_prefix(options.get("prefix","/app"))
    from .core_router_versioned_group import _http_route_inventory
    if any(r["path"] in (prefix,prefix+"/{path:path}") for r in _http_route_inventory(app)):raise ValueError("SPA route already registered")
    app.include_router(strict_spa_router(html,**options))
    return app
