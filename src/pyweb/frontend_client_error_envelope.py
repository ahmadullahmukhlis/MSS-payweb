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
