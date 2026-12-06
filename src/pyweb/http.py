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
