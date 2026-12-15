"""Download an authorized CSV resource page."""
import re
from urllib.parse import quote
from fastapi import APIRouter,Depends,HTTPException,Query,Response
from .nova_resources import AdminResources
from .nova_csv_export import export_page

def attachment_header(name):
    filename=name+".csv"
    if re.fullmatch(r"[A-Za-z0-9_-]+\.csv",filename):return 'attachment; filename="'+filename+'"'
    return "attachment; filename=\"export.csv\"; filename*=UTF-8''"+quote(filename,safe="")

def csv_router(service,current_user):
    if not isinstance(service,AdminResources) or not callable(current_user):raise TypeError("Registry and authentication required")
    router=APIRouter(prefix="/admin/exports")
    safe={"Cache-Control":"private, no-store","X-Content-Type-Options":"nosniff"}
    @router.get("/{name}")
    def download(name:str,after:int=Query(0,ge=0,lt=2**63),limit:int=Query(100,ge=1,le=100),user=Depends(current_user)):
        if user is None:raise HTTPException(401,"Authentication required",headers=safe)
        try:result=export_page(service,user,name,after=after,limit=limit)
        except PermissionError:raise HTTPException(403,"Export denied",headers=safe) from None
        except ValueError:raise HTTPException(422,"Invalid export",headers=safe) from None
        except HTTPException as exc:raise HTTPException(exc.status_code,exc.detail,headers={**(exc.headers or {}),**safe}) from None
        headers={**safe,"Content-Disposition":attachment_header(name)}
        if result["next_after"] is not None:headers["X-Next-After"]=str(result["next_after"])
        return Response(content=result["content"],media_type="text/csv",headers=headers)
    return router
