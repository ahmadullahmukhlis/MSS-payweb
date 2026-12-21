from fastapi import Request, Response, HTTPException
from starlette.responses import JSONResponse, RedirectResponse, FileResponse, HTMLResponse
import httpx
class Controller: pass
class Http:
    @staticmethod
    def client(**kwargs): return httpx.Client(timeout=kwargs.pop('timeout',10),**kwargs)
    @staticmethod
    def async_client(**kwargs): return httpx.AsyncClient(timeout=kwargs.pop('timeout',10),**kwargs)
def abort(status,detail=None): raise HTTPException(status_code=status,detail=detail)
def redirect(url,status=303): return RedirectResponse(url,status_code=status)

def abort_if(condition, status, detail=None):
    if condition: abort(status,detail)

def abort_unless(condition, status, detail=None):
    if not condition: abort(status,detail)

def json_response(value, *, status=200, headers=None):
    return JSONResponse(value,status_code=status,headers=headers)

def text_response(value, *, status=200, headers=None):
    from starlette.responses import PlainTextResponse
    return PlainTextResponse(value,status_code=status,headers=headers)

def html_response(value, *, status=200, headers=None):
    return HTMLResponse(value,status_code=status,headers=headers)

def no_content(*, headers=None):
    return Response(status_code=204,headers=headers)

def created(value, *, location=None, headers=None):
    result=JSONResponse(value,status_code=201,headers=headers)
    if location is not None:
        from .url_components import relative_target
        result.headers['Location']=relative_target(location)
    return result

def accepted(value, *, headers=None):
    return JSONResponse(value,status_code=202,headers=headers)

def stream_response(chunks, *, media_type='application/octet-stream', status=200, headers=None):
    from starlette.responses import StreamingResponse
    return StreamingResponse(chunks,media_type=media_type,status_code=status,headers=headers)

def download_response(path, *, filename=None, media_type=None, headers=None):
    # Only pass application-authorized filesystem paths to this helper.
    return FileResponse(path,filename=filename,media_type=media_type,headers=headers)
