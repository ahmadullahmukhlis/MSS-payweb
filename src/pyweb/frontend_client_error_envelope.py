from fastapi.exceptions import RequestValidationError
from starlette.responses import JSONResponse

def install_validation_envelope(app,*,maximum=100,include_summary=False):
    if type(maximum) is not int or not 1<=maximum<=1000 or type(include_summary) is not bool:
        raise ValueError("Invalid validation envelope policy")
    @app.exception_handler(RequestValidationError)
    async def validation_error(request,exc):
        errors=exc.errors()
        fields=[]
        for error in errors[:maximum]:
            location=error.get("loc",())
            source=location[0] if location and location[0] in ("body","query","path","header","cookie") else "request"
            fields.append({"source":source,"message":"Invalid input"})
        payload={"code":"validation_failed","errors":fields}
        if include_summary:
            payload.update({"total_errors":len(errors),"truncated":len(errors)>maximum})
        return JSONResponse(payload,status_code=422,headers={"Cache-Control":"no-store"})
    return app

def safe_source(location):
    return location[0] if isinstance(location,(list,tuple)) and location and location[0] in ("body","query","path","header","cookie") else "request"

def safe_errors(errors,*,limit=100):
    from itertools import islice
    if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid error limit")
    return [{"source":safe_source(e.get("loc")),"message":"Invalid input"} for e in islice(errors,limit)]

def validation_payload(errors,*,limit=100):
    return {"code":"validation_failed","errors":safe_errors(errors,limit=limit)}

def validation_response(errors,*,limit=100):
    return JSONResponse(validation_payload(errors,limit=limit),status_code=422,headers={"Cache-Control":"no-store"})

def error_payload(status):
    codes={400:"bad_request",401:"authentication_required",403:"forbidden",404:"not_found",409:"conflict",429:"rate_limited",500:"internal_error",503:"unavailable"}
    if type(status) is not int or status not in codes:raise ValueError("Unsupported status")
    return {"code":codes[status]}

def safe_error_response(status):
    return JSONResponse(error_payload(status),status_code=status,headers={"Cache-Control":"no-store"})

def error_source_counts(errors,*,limit=100):
    from collections import Counter
    return dict(Counter(e["source"] for e in safe_errors(errors,limit=limit)))

def install_bounded_validation(app,*,limit=100):
    safe_errors([],limit=limit)
    @app.exception_handler(RequestValidationError)
    async def handler(request,exc):return validation_response(exc.errors(),limit=limit)
    return app

def install_safe_status(app,status):
    error_payload(status)
    if status not in (400,403,404,409,500,503):raise ValueError("Status requires application-specific headers")
    @app.exception_handler(status)
    async def handler(request,exc):return safe_error_response(status)
    return app

def install_frontend_errors(app,*,limit=100,statuses=(404,)):
    safe_errors([],limit=limit)
    if not isinstance(statuses,(tuple,list)) or len(set(statuses))!=len(statuses) or any(s not in (400,403,404,409,500,503) for s in statuses):raise ValueError("Invalid status selection")
    install_bounded_validation(app,limit=limit)
    for status in statuses:install_safe_status(app,status)
    return app
