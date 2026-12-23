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

def problem_response(status,title,*,detail=None,type_uri='about:blank'):
    if type(status) is not int or not 400<=status<=599 or not isinstance(title,str) or not title: raise ValueError('Invalid problem')
    if not isinstance(type_uri,str) or detail is not None and not isinstance(detail,str): raise ValueError('Invalid problem fields')
    body={'type':type_uri,'title':title,'status':status}
    if detail is not None: body['detail']=detail
    return JSONResponse(body,status_code=status,media_type='application/problem+json',headers={'Cache-Control':'no-store'})

def not_modified(*,etag=None):
    headers={}
    if etag is not None:
        import re
        if not isinstance(etag,str) or not re.fullmatch(r'(?:W/)?"[!#-~]*"',etag): raise ValueError('Invalid ETag')
        headers['ETag']=etag
    return Response(status_code=304,headers=headers)

def service_unavailable(retry_after=60):
    if type(retry_after) is not int or not 1<=retry_after<=86400: raise ValueError('Invalid retry interval')
    return JSONResponse({'message':'Service unavailable'},status_code=503,headers={'Retry-After':str(retry_after),'Cache-Control':'no-store'})

def too_many_requests(retry_after=60):
    if type(retry_after) is not int or not 1<=retry_after<=86400: raise ValueError('Invalid retry interval')
    return JSONResponse({'message':'Too many requests'},status_code=429,headers={'Retry-After':str(retry_after),'Cache-Control':'no-store'})

def local_redirect(path,*,status=303):
    from .url_components import relative_target
    if type(status) is not int or status not in (301,302,303,307,308): raise ValueError('Invalid redirect status')
    return RedirectResponse(relative_target(path),status_code=status)

def private_json(value,*,status=200):
    return JSONResponse(value,status_code=status,headers={'Cache-Control':'private, no-store'})

def public_json(value,*,max_age=60):
    if type(max_age) is not int or not 0<=max_age<=31536000: raise ValueError('Invalid cache lifetime')
    return JSONResponse(value,headers={'Cache-Control':f'public, max-age={max_age}'})

def json_attachment(value,filename):
    import re
    if not isinstance(filename,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,199}\.json',filename): raise ValueError('Invalid filename')
    return JSONResponse(value,headers={'Content-Disposition':f'attachment; filename="{filename}"','Cache-Control':'no-store'})

def method_not_allowed(methods):
    if not isinstance(methods,(list,tuple)) or not methods or any(m not in ('GET','HEAD','POST','PUT','PATCH','DELETE','OPTIONS') for m in methods): raise ValueError('Invalid methods')
    return Response(status_code=405,headers={'Allow':', '.join(dict.fromkeys(methods))})

def reset_content():
    return Response(status_code=205,headers={'Cache-Control':'no-store'})
