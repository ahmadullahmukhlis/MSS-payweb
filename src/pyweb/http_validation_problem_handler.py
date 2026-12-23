import re
from dataclasses import dataclass
from fastapi.exceptions import RequestValidationError
from .http_problem_details import problem,validation_problem

def public_field(location):
    if not isinstance(location,(tuple,list)) or not 1<=len(location)<=16:return "request"
    return ".".join(str(v) if type(v) is int and 0<=v<=100000 or isinstance(v,str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]{0,63}",v) else "field" for v in location)

def public_validation_message(code):
    return {"missing":"Field required","string_type":"Expected a string","int_type":"Expected an integer","int_parsing":"Expected an integer","bool_type":"Expected a boolean","list_type":"Expected a list","dict_type":"Expected an object","string_too_short":"Value too short","string_too_long":"Value too long","extra_forbidden":"Unexpected field"}.get(code,"Invalid value")

def validation_errors(errors,*,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=100:raise ValueError("Invalid error limit")
    from itertools import islice
    result={}
    for row in islice(errors,maximum):
        field=public_field(row.get("loc"))
        value=public_validation_message(row.get("type"))
        messages=result.setdefault(field,[])
        if value not in messages and len(messages)<20:messages.append(value)
    return result or {"request":["Invalid value"]}

def request_validation_response(error):
    if not isinstance(error,RequestValidationError):raise TypeError("Expected request validation error")
    return validation_problem(validation_errors(error.errors()))

@dataclass(frozen=True)
class PublicDomainError(Exception):
    code:str
    def __post_init__(self):
        error_code(self.code)

def error_code(value):
    if not isinstance(value,str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,63}",value):raise ValueError("Invalid domain error code")
    return value

def domain_error_catalog(entries):
    if not isinstance(entries,dict) or len(entries)>100:raise ValueError("Invalid error catalog")
    result={}
    for code,(status,title) in entries.items():
        if type(status) is not int or not 400<=status<=499 or not isinstance(title,str) or not 1<=len(title)<=128:raise ValueError("Invalid public error")
        result[error_code(code)]=(status,title)
    return result

def domain_error_response(error,catalog):
    if not isinstance(error,PublicDomainError):raise TypeError("Expected domain error")
    selected=domain_error_catalog(catalog).get(error.code)
    if selected is None:return problem(500,"Internal Server Error")
    status,title=selected
    return problem(status,title,extensions={"code":error.code})

async def validation_handler(request,error):
    return request_validation_response(error)

def install_validation_problem_handler(app):
    app.add_exception_handler(RequestValidationError,validation_handler)
    return app

def install_domain_problem_handler(app,catalog):
    rows=domain_error_catalog(catalog)
    async def handler(request,error):return domain_error_response(error,rows)
    app.add_exception_handler(PublicDomainError,handler)
    return app
