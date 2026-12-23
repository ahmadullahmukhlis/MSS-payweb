from dataclasses import dataclass,field
from typing import Mapping
@dataclass(frozen=True)
class Problem:
    status:int
    title:str
    detail:str=""
    type:str="about:blank"
    instance:str|None=None
    extensions:Mapping=field(default_factory=dict)
    def __post_init__(self):
        if type(self.status) is not int or not 400<=self.status<=599:raise ValueError("Invalid problem status")
        if set(self.extensions)&{"status","title","detail","type","instance"}:raise ValueError("Reserved extension")
    def as_dict(self):
        result={"status":self.status,"title":self.title,"type":self.type}
        if self.detail:result["detail"]=self.detail
        if self.instance:result["instance"]=self.instance
        return {**result,**self.extensions}
def bad_request(detail=""):return Problem(400,"Bad Request",detail)
def unauthorized(detail=""):return Problem(401,"Unauthorized",detail)
def forbidden(detail=""):return Problem(403,"Forbidden",detail)
def not_found(detail=""):return Problem(404,"Not Found",detail)
def conflict(detail=""):return Problem(409,"Conflict",detail)
def gone(detail=""):return Problem(410,"Gone",detail)
def validation_problem(errors):return Problem(422,"Validation Failed",extensions={"errors":errors})
def too_many_requests(detail=""):return Problem(429,"Too Many Requests",detail)
def unavailable(detail=""):return Problem(503,"Service Unavailable",detail)
def internal_error():return Problem(500,"Internal Server Error")
def problem_response(problem,headers=None):
    from fastapi.responses import JSONResponse
    return JSONResponse(problem.as_dict(),status_code=problem.status,media_type="application/problem+json",headers=headers)
def problem_from_status(status):
    from http import HTTPStatus
    try:title=HTTPStatus(status).phrase
    except ValueError:title="Request Failed"
    return Problem(status,title)


def problem_with_detail(problem, detail):
    from dataclasses import replace
    if not isinstance(problem, Problem) or not isinstance(detail, str):
        raise TypeError("Expected problem and text")
    return replace(problem, detail=detail)


def problem_with_instance(problem, instance):
    from dataclasses import replace
    if not isinstance(problem, Problem) or not isinstance(instance, str) or not instance or any(ord(c) < 32 or ord(c) == 127 for c in instance):
        raise ValueError("Invalid problem instance")
    return replace(problem, instance=instance)


def problem_with_extensions(problem, extensions):
    from dataclasses import replace
    from copy import deepcopy
    if not isinstance(problem, Problem) or not isinstance(extensions, Mapping):
        raise TypeError("Expected problem and mapping")
    if any(not isinstance(key, str) or not key for key in extensions):
        raise ValueError("Invalid extension keys")
    return replace(problem, extensions=deepcopy({**problem.extensions, **extensions}))


def problem_without_extensions(problem, *keys):
    from dataclasses import replace
    from copy import deepcopy
    if not isinstance(problem, Problem) or any(not isinstance(key, str) for key in keys):
        raise TypeError("Invalid extension selection")
    return replace(problem, extensions=deepcopy({key: value for key, value in problem.extensions.items() if key not in keys}))


def problem_public(problem, *, allowed_extensions=()):
    """Suppress details, instance and unapproved extensions for a public response."""
    from copy import deepcopy
    if not isinstance(problem, Problem) or not isinstance(allowed_extensions, (tuple, list, set, frozenset)):
        raise TypeError("Invalid public problem policy")
    return Problem(problem.status, problem_from_status(problem.status).title,
                   extensions=deepcopy({k: v for k, v in problem.extensions.items() if k in allowed_extensions}))


def problem_from_mapping(value):
    from copy import deepcopy
    if not isinstance(value, Mapping) or not {"status", "title"} <= set(value):
        raise ValueError("Invalid problem document")
    if any(not isinstance(k, str) or not k for k in value):
        raise ValueError("Invalid problem field")
    for key in ("title", "detail", "type", "instance"):
        if key in value and not isinstance(value[key], str):
            raise ValueError("Expected text problem field")
    if not value["title"]:
        raise ValueError("Missing title")
    return Problem(value["status"], value["title"], value.get("detail", ""), value.get("type", "about:blank"),
                   value.get("instance"), deepcopy({k: v for k, v in value.items() if k not in {"status","title","detail","type","instance"}}))


def problem_json(problem, *, maximum=65536):
    import json
    if not isinstance(problem, Problem):
        raise TypeError("Expected problem")
    if type(maximum) is not int or not 1 <= maximum <= 1048576:
        raise ValueError("Invalid response budget")
    data = json.dumps(problem.as_dict(), ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")
    if len(data) > maximum:
        raise ValueError("Problem exceeds response budget")
    return data


def bounded_problem_response(problem, *, maximum=65536, headers=None):
    from starlette.responses import Response
    response = Response(problem_json(problem, maximum=maximum), status_code=problem.status,
                        media_type="application/problem+json", headers=headers)
    response.headers["content-type"] = "application/problem+json"
    return response


def retryable_problem(problem):
    if not isinstance(problem, Problem):
        raise TypeError("Expected problem")
    return problem.status in (408, 425, 429, 502, 503, 504)


def retry_problem_response(problem, seconds):
    if not retryable_problem(problem):
        raise ValueError("Problem status is not retryable")
    if type(seconds) is not int or not 0 <= seconds <= 86400:
        raise ValueError("Invalid Retry-After seconds")
    return bounded_problem_response(problem, headers={"Retry-After": str(seconds), "Cache-Control": "no-store"})

def problem_is_client_error(problem):
    return 400<=problem.status<500

def problem_is_server_error(problem):
    return 500<=problem.status<=599

def problem_with_type(problem,type_uri):
    from dataclasses import replace
    from urllib.parse import urlsplit
    if not isinstance(problem,Problem) or not isinstance(type_uri,str) or not type_uri or len(type_uri)>2048 or any(c.isspace() or ord(c)<32 or ord(c)==127 for c in type_uri): raise ValueError('Invalid problem type')
    parsed=urlsplit(type_uri)
    if type_uri!='about:blank' and (parsed.scheme not in ('https','http') or not parsed.hostname or parsed.username is not None or parsed.password is not None): raise ValueError('Invalid problem type')
    return replace(problem,type=type_uri)

def problem_with_title(problem,title):
    from dataclasses import replace
    if not isinstance(problem,Problem) or not isinstance(title,str) or not title.strip() or len(title)>1024: raise ValueError('Invalid title')
    return replace(problem,title=title)

def problem_validation_fields(problem):
    from collections.abc import Mapping
    errors=problem.extensions.get('errors',{})
    if not isinstance(errors,Mapping) or len(errors)>1000 or any(not isinstance(k,str) or not isinstance(v,(tuple,list)) or any(not isinstance(m,str) for m in v) for k,v in errors.items()): raise ValueError('Invalid field errors')
    return {k:tuple(v) for k,v in errors.items()}

def problem_select_fields(problem,fields):
    if not isinstance(fields,(list,tuple)) or len(fields)>1000 or any(not isinstance(f,str) for f in fields): raise ValueError('Invalid fields')
    errors=problem_validation_fields(problem)
    return problem_with_extensions(problem,{'errors':{f:list(errors[f]) for f in fields if f in errors}})

def problem_error_count(problem):
    return sum(len(v) for v in problem_validation_fields(problem).values())

def problem_localize(problem,translate):
    from .orm_tools import sync_call
    if not callable(translate): raise TypeError('Expected translator')
    result=problem_with_title(problem,sync_call(translate,problem.title))
    if problem.detail: result=problem_with_detail(result,sync_call(translate,problem.detail))
    return result

def problem_public_validation(problem,*,allowed_fields):
    result=problem_public(problem,allowed_extensions=('errors',))
    return problem_select_fields(result,allowed_fields)

def problem_correlation(problem,request_id):
    import re
    if not isinstance(request_id,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',request_id): raise ValueError('Invalid request ID')
    return problem_with_extensions(problem,{'request_id':request_id})
