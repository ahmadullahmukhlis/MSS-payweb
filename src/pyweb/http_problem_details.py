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
