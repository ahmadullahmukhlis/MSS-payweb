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
