from starlette.responses import RedirectResponse

def redirect_to(request,name,*,parameters=None,status=303):
    if status not in (302,303,307,308):raise ValueError("Invalid redirect status")
    path=request.app.url_path_for(name,**(parameters or {}))
    return RedirectResponse(str(path),status_code=status)
