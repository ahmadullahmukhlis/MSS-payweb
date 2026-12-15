"""Application-owned administrative CRUD callbacks with transactional row checks."""
from dataclasses import dataclass
from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,ValidationError
from sqlalchemy import select
from .nova_actions import RecordActions
from .nova_resources import AdminResources
@dataclass(frozen=True)
class Mutation:
    schema:type
    handler:object
    def __post_init__(self):
        if not isinstance(self.schema,type) or not issubclass(self.schema,BaseModel) or not callable(self.handler):raise TypeError("Typed mutation required")
    def validate(self,data):
        if not isinstance(data,dict) or set(data)-self.schema.model_fields.keys():raise HTTPException(422,"Invalid data")
        try:return self.schema.model_validate(data,strict=True)
        except ValidationError:raise HTTPException(422,"Invalid data") from None
class CRUD:
    def __init__(self,resources,mutations):
        if not isinstance(resources,AdminResources):raise TypeError("Resource registry required")
        self.resources=resources;self.records=RecordActions(resources,{})
        self.mutations=dict(mutations)
        for key,value in self.mutations.items():
            if not isinstance(key,tuple) or len(key)!=2 or key[0] not in resources.resources or key[1] not in ("create","update","delete") or not isinstance(value,Mutation):raise ValueError("Invalid mutation registry")
    def execute(self,user,name,operation,data,identity=None):
        if user is None:raise HTTPException(401,"Authentication required")
        resource=self.resources.resources.get(name)
        mutation=self.mutations.get((name,operation))
        if resource is None or mutation is None or resource.authorize(user,operation) is not True:raise HTTPException(404,"Operation unavailable")
        value=mutation.validate(data)
        with self.resources.db.transaction() as s:
            if operation=="create":
                row=mutation.handler(s,user,value)
                if not isinstance(row,resource.model):raise TypeError("Expected created model")
                s.add(row);s.flush();identity=getattr(row,resource.pk.key)
            else:
                _,row=self.records._record(s,user,name,identity,operation,lock=True)
                mutation.handler(s,user,row,value);s.flush()
            if operation=="delete":
                # Verify by primary key rather than the user's scope: changing
                # ownership must not masquerade as deletion.
                remaining=s.scalar(select(resource.model).where(resource.pk==identity)
                    .execution_options(populate_existing=True))
                if remaining is not None and getattr(remaining,"deleted_at",None) is None:
                    raise HTTPException(409,"Record was not deleted")
            if operation!="delete":
                # Recheck the output scope after writes, rolling back unauthorized changes.
                _,row=self.records._record(s,user,name,identity,operation)
                return {"id":identity,"fields":{f:getattr(row,f) for f in resource.fields}}
        return {"id":identity,"deleted":True}
def crud_router(service,current_user):
    router=APIRouter(prefix="/admin/resources")
    @router.post("/{name}",status_code=201)
    def create(name:str,data:dict,response:Response,user=Depends(current_user)):
        response.headers["Cache-Control"]="no-store"
        return service.execute(user,name,"create",data)
    @router.patch("/{name}/{identity}")
    def update(name:str,identity:int,data:dict,response:Response,user=Depends(current_user)):
        response.headers["Cache-Control"]="no-store"
        return service.execute(user,name,"update",data,identity)
    @router.delete("/{name}/{identity}",status_code=204)
    def delete(name:str,identity:int,user=Depends(current_user)):
        service.execute(user,name,"delete",{},identity)
        return Response(status_code=204,headers={"Cache-Control":"no-store"})
    return router
