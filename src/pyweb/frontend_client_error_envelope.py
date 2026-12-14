from fastapi.exceptions import RequestValidationError
from starlette.responses import JSONResponse

def install_validation_envelope(app):
    @app.exception_handler(RequestValidationError)
    async def validation_error(request,exc):
        fields=[]
        for error in exc.errors()[:100]:
            location=error.get("loc",())
            # Only expose framework-controlled input locations; never raw submitted values.
            source=location[0] if location and location[0] in ("body","query","path","header","cookie") else "request"
            fields.append({"source":source,"message":"Invalid input"})
        return JSONResponse({"code":"validation_failed","errors":fields},status_code=422,headers={"Cache-Control":"no-store"})
    return app
