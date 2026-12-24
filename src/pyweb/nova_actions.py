"""Explicitly authorized per-record actions for the administrative registry."""
from dataclasses import dataclass
import re
from pydantic import BaseModel,ValidationError
from sqlalchemy import select
from fastapi import APIRouter,Depends,HTTPException,Response
from .nova_resources import AdminResources
from .orm_tools import sync_call

@dataclass(frozen=True)
class Action:
    schema:type
    handler:object
    authorize:object
    def __post_init__(self):
        if not isinstance(self.schema,type) or not issubclass(self.schema,BaseModel) or not callable(self.handler) or not callable(self.authorize):
            raise TypeError("Typed action and policy required")

class RecordActions:
    def __init__(self,resources,actions):
        if not isinstance(resources,AdminResources):raise TypeError("AdminResources required")
        self.resources=resources;self.actions=dict(actions)
        if len(self.actions)>100 or any(not isinstance(key,tuple) or len(key)!=2 or key[0] not in resources.resources or not isinstance(key[1],str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}",key[1]) or not isinstance(value,Action) for key,value in self.actions.items()):
            raise ValueError("Invalid action registry")

    def _record(self,s,user,name,identity,operation,*,lock=False):
        if user is None:raise HTTPException(401,'Authentication required')
        resource=self.resources.resources.get(name)
        if resource is None or sync_call(resource.authorize,user,operation) is not True:
            raise HTTPException(404,"Resource unavailable")
        if type(identity) is not int or identity<=0:raise HTTPException(404,"Record unavailable")
        predicate=sync_call(resource.scope,user)
        if predicate is None:raise HTTPException(403,"Row scope required")
        stmt=select(resource.model).where(predicate,resource.pk==identity)
        if hasattr(resource.model,"deleted_at"):stmt=stmt.where(resource.model.deleted_at.is_(None))
        if lock:stmt=stmt.with_for_update()
        row=s.scalar(stmt)
        if row is None:raise HTTPException(404,"Record unavailable")
        return resource,row

    def detail(self,user,name,identity):
        if user is None:raise HTTPException(401,'Authentication required')
        with self.resources.db.transaction() as s:
            resource,row=self._record(s,user,name,identity,"view")
            return {"id":identity,"fields":{field:getattr(row,field) for field in resource.fields}}

    def execute(self,user,name,identity,action,data):
        if user is None:raise HTTPException(401,'Authentication required')
        definition=self.actions.get((name,action))
        if definition is None:raise HTTPException(404,"Action unavailable")
        if not isinstance(data,dict) or set(data)-definition.schema.model_fields.keys():
            raise HTTPException(422,"Invalid action data")
        try:validated=definition.schema.model_validate(data,strict=True)
        except ValidationError:raise HTTPException(422,"Invalid action data") from None
        with self.resources.db.transaction() as s:
            resource,row=self._record(s,user,name,identity,"action:"+action,lock=True)
            if sync_call(definition.authorize,user,row) is not True:raise HTTPException(403,"Action denied")
            sync_call(definition.handler,s,row,validated)
            s.flush()
        return {"completed":True}

def action_router(service,current_user):
    router=APIRouter(prefix="/admin/resources")
    @router.get("/{name}/{identity}")
    def detail(name:str,identity:int,response:Response,user=Depends(current_user)):
        response.headers["Cache-Control"]="no-store"
        return service.detail(user,name,identity)
    @router.post("/{name}/{identity}/actions/{action}")
    def execute(name:str,identity:int,action:str,data:dict,response:Response,user=Depends(current_user)):
        response.headers["Cache-Control"]="no-store"
        return service.execute(user,name,identity,action,data)
    return router
