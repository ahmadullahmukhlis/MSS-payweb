from fastapi import HTTPException
from starlette.responses import JSONResponse

def problem(status,title,*,detail=None,type_uri="about:blank",instance=None,extensions=None):
    if type(status) is not int or not 400<=status<=599 or not isinstance(title,str) or not title:
        raise ValueError("Invalid problem")
    reserved={"type","title","status","detail","instance"}
    extensions=dict(extensions or {})
    if reserved.intersection(extensions): raise ValueError("Reserved problem member")
    data={"type":type_uri,"title":title,"status":status}
    if detail is not None: data["detail"]=detail
    if instance is not None: data["instance"]=instance
    return JSONResponse({**data,**extensions},status_code=status,media_type="application/problem+json",headers={"Cache-Control":"no-store"})

def install_problem_handler(app):
    from http import HTTPStatus
    from starlette.exceptions import HTTPException as StarletteHTTPException
    async def handle(request,exc):
        try: title=HTTPStatus(exc.status_code).phrase
        except ValueError: title="Request failed"
        response=problem(exc.status_code,title)
        for name,value in (exc.headers or {}).items():
            if name.lower() in {"www-authenticate","retry-after","allow"}: response.headers[name]=value
        return response
    app.add_exception_handler(StarletteHTTPException,handle)

def validation_problem(errors,*,instance=None):
    if not isinstance(errors,dict) or not errors or len(errors)>100:raise ValueError("Invalid field errors")
    clean={}
    for key,messages in errors.items():
        if not isinstance(key,str) or not key or not isinstance(messages,(list,tuple)) or not 1<=len(messages)<=20 or any(not isinstance(v,str) or len(v)>512 for v in messages):raise ValueError("Invalid field errors")
        clean[key]=list(messages)
    return problem(422,"Validation failed",instance=instance,extensions={"errors":clean})

def authentication_problem(scheme="Bearer"):
    import re
    if not isinstance(scheme,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}",scheme):raise ValueError("Invalid authentication scheme")
    response=problem(401,"Authentication required")
    response.headers["WWW-Authenticate"]=scheme
    return response

def authorization_problem():
    return problem(403,"Forbidden")

def missing_resource_problem(*,instance=None):
    return problem(404,"Resource not found",instance=instance)

def conflict_problem(code):
    import re
    if not isinstance(code,str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,63}",code):raise ValueError("Invalid conflict code")
    return problem(409,"Conflict",extensions={"code":code})

def precondition_problem(*,required=False):
    if type(required) is not bool:raise ValueError("Invalid precondition policy")
    return problem(428,"Precondition required") if required else problem(412,"Precondition failed")

def rate_limit_problem(seconds):
    if type(seconds) is not int or not 0<=seconds<=86400:raise ValueError("Invalid retry delay")
    response=problem(429,"Too many requests")
    response.headers["Retry-After"]=str(seconds)
    return response

def service_unavailable_problem(seconds=None):
    response=problem(503,"Service unavailable")
    if seconds is not None:
        if type(seconds) is not int or not 0<=seconds<=86400:raise ValueError("Invalid retry delay")
        response.headers["Retry-After"]=str(seconds)
    return response

def method_problem(methods):
    from .http_methods import allow_header
    value=allow_header(methods)
    if not value:raise ValueError("Expected allowed methods")
    response=problem(405,"Method not allowed")
    response.headers["Allow"]=value
    return response

def problem_with_trace(status,title,trace_id):
    import re
    if not isinstance(trace_id,str) or not re.fullmatch(r"[a-f0-9]{32}",trace_id):raise ValueError("Invalid trace ID")
    return problem(status,title,extensions={"trace_id":trace_id})

import re

def _coded_problem(status,title,code):
    if code is not None and (not isinstance(code,str) or not re.fullmatch(r'[a-z][a-z0-9_]{0,63}',code)): raise ValueError('Invalid code')
    return problem(status,title,extensions={} if code is None else {'code':code})

def bad_request_problem(code=None):
    return _coded_problem(400,'Bad request',code)

def gone_problem(code=None):
    return _coded_problem(410,'Resource gone',code)

def payload_too_large_problem(max_bytes=None):
    if max_bytes is not None and (type(max_bytes) is not int or max_bytes<1): raise ValueError('Invalid size')
    return problem(413,'Payload too large',extensions={} if max_bytes is None else {'max_bytes':max_bytes})

def unsupported_media_problem(available):
    if not isinstance(available,(tuple,list)) or not 1<=len(available)<=32 or any(not isinstance(v,str) or not re.fullmatch(r'[A-Za-z0-9.+_-]+/[A-Za-z0-9.+_-]+',v) for v in available): raise ValueError('Invalid media selection')
    return problem(415,'Unsupported media type',extensions={'supported_media':list(available)})

def not_acceptable_problem(available):
    if not isinstance(available,(tuple,list)) or len(available)>32 or any(not isinstance(v,str) or not 1<=len(v)<=128 for v in available): raise ValueError('Invalid representations')
    return problem(406,'Not acceptable',extensions={'available':list(available)})

def locked_problem(code=None):
    return _coded_problem(423,'Resource locked',code)

def dependency_problem(code=None):
    return _coded_problem(424,'Failed dependency',code)

def gateway_timeout_problem():
    return problem(504,'Gateway timeout')

def range_problem(size):
    from .http_range import unsatisfied_range
    response=problem(416,'Range not satisfiable');response.headers['Content-Range']=unsatisfied_range(size);return response

def problem_from_status(status):
    from http import HTTPStatus
    if type(status) is not int or not 400<=status<=599: raise ValueError('Invalid error status')
    try: title=HTTPStatus(status).phrase
    except ValueError: title='Request failed'
    return problem(status,title)
