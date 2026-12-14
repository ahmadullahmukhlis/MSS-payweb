"""Resource filtering with a server-owned type catalog."""
from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,ConfigDict,Field
from .nova_resources import AdminResources
from .nova_filters import filtered_page
class FilterRequest(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    filters:dict
    after:int=Field(0,ge=0,lt=2**63)
    limit:int=Field(20,ge=1,le=100)
def filter_router(service,current_user,*,catalog):
    if not isinstance(service,AdminResources) or not callable(current_user) or not isinstance(catalog,dict):
        raise TypeError("Trusted resource registry and catalog required")
    rules={}
    for name,fields in catalog.items():
        if name not in service.resources or not isinstance(fields,dict) or not set(fields)<=set(service.resources[name].fields) or any(t not in (str,int,bool) for t in fields.values()):
            raise ValueError("Invalid filter catalog")
        rules[name]=dict(fields)
    router=APIRouter(prefix="/admin/filters")
    headers={"Cache-Control":"private, no-store"}
    @router.post("/{name}")
    def listing(name:str,data:FilterRequest,response:Response,user=Depends(current_user)):
        response.headers.update(headers)
        if name not in rules:raise HTTPException(404,"Resource unavailable",headers=headers)
        try:return filtered_page(service,user,name,data.filters,allowed=rules[name],after=data.after,limit=data.limit)
        except ValueError:raise HTTPException(422,"Invalid filter",headers=headers) from None
        except HTTPException as exc:raise HTTPException(exc.status_code,exc.detail,headers={**(exc.headers or {}),**headers}) from None
    return router
