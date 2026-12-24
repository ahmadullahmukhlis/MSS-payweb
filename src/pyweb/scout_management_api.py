"""Explicit index administration with per-document and settings policies."""
from fastapi import APIRouter,Depends,HTTPException,Response,Path
from pydantic import BaseModel,ConfigDict,Field
from .scout import MeiliEngine
from .scout_settings import configure_index
from .scout_delete_batch import delete_documents,authorize_deletion,deletion_digest
from fastapi import Query
import hmac
from .scout_health import index_health
from .orm_tools import sync_call
from .scout_search_errors import search_result
class Settings(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    searchable:list[str]=Field(min_length=1,max_length=64)
    filterable:list[str]=Field(default_factory=list,max_length=64)
    sortable:list[str]=Field(default_factory=list,max_length=64)
class Deletion(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    identities:list[str]=Field(min_length=1,max_length=500)
class ConfirmedDeletion(Deletion):
    digest:str=Field(pattern=r'^[a-f0-9]{64}
    if not isinstance(engine,MeiliEngine) or not callable(current_user) or not callable(authorize):
        raise TypeError("Trusted index and policies required")
    router=APIRouter(prefix="/search/admin")
    headers={"Cache-Control":"private, no-store"}
    def permit(user,action,index,resource):
        return user is not None and sync_call(authorize,user,action,index,resource) is True

    @router.get("/health")
    def health(response:Response,user=Depends(current_user)):
        response.headers.update(headers)
        return search_result(lambda:index_health(engine,user,lambda u,i:permit(u,"health",i,None)),headers=headers)

    @router.get("/tasks/{uid}")
    def task(response:Response,uid:int=Path(ge=0,lt=2**63),user=Depends(current_user)):
        response.headers.update(headers)
        if not permit(user,"task",engine.index,uid):
            raise HTTPException(403,"Search denied",headers=headers)
        return {"task":uid,"status":search_result(lambda:engine.task(uid),headers=headers)}

    @router.post("/delete-documents/preview")
    def preview(data:Deletion,response:Response,user=Depends(current_user)):
        response.headers.update(headers)
        try:
            plan=authorize_deletion(engine,user,data.identities,lambda u,i,k:permit(u,"delete",i,k))
        except PermissionError:raise HTTPException(403,"Search denied",headers=headers) from None
        except ValueError:raise HTTPException(422,"Invalid identifiers",headers=headers) from None
        return {"index":plan["index"],"count":len(plan["identities"]),
                "digest":deletion_digest(engine,plan["identities"])}

    @router.get("/tasks")
    def tasks(response:Response,uids:list[int]=Query(min_length=1,max_length=100),user=Depends(current_user)):
        response.headers.update(headers)
        if any(not 0<=uid<2**63 for uid in uids) or len(set(uids))!=len(uids):
            raise HTTPException(422,"Invalid tasks",headers=headers)
        if any(not permit(user,"task",engine.index,uid) for uid in uids):
            raise HTTPException(403,"Search denied",headers=headers)
        return {"tasks":[{"task":uid,"status":search_result(lambda:engine.task(uid),headers=headers)} for uid in uids]}

    @router.post("/delete-documents/confirmed",status_code=202)
    def confirmed(data:ConfirmedDeletion,response:Response,user=Depends(current_user)):
        response.headers.update(headers)
        try:
            plan=authorize_deletion(engine,user,data.identities,lambda u,i,k:permit(u,"delete",i,k))
            if not hmac.compare_digest(data.digest,deletion_digest(engine,plan["identities"])):
                raise ValueError("Deletion plan changed")
        except PermissionError:raise HTTPException(403,"Search denied",headers=headers) from None
        except ValueError:raise HTTPException(422,"Invalid confirmation",headers=headers) from None
        return {"task":search_result(lambda:engine.delete_documents(plan["identities"]),headers=headers)}

    @router.patch("/settings",status_code=202)
    def settings(data:Settings,response:Response,user=Depends(current_user)):
        response.headers.update(headers)
        fields=[*data.searchable,*data.filterable,*data.sortable]
        if any(f not in engine.fields for f in fields) or any(len(v)!=len(set(v)) for v in (data.searchable,data.filterable,data.sortable)):
            raise HTTPException(422,"Invalid fields",headers=headers)
        return {"task":search_result(lambda:configure_index(engine,user,lambda u,i,s:permit(u,"settings",i,s),**data.model_dump()),headers=headers)}
    @router.post("/delete-documents",status_code=202)
    def delete(data:Deletion,response:Response,user=Depends(current_user)):
        from .scout import _key
        response.headers.update(headers)
        if require_confirmation:raise HTTPException(409,'Confirmed deletion required',headers=headers)
        try:
            keys=[_key(k) for k in data.identities]
            if len(keys)!=len(set(keys)):raise ValueError("Duplicate identifiers")
        except ValueError:raise HTTPException(422,"Invalid identifiers",headers=headers) from None
        return {"task":search_result(lambda:delete_documents(engine,user,keys,lambda u,i,k:permit(u,"delete",i,k)),headers=headers)}
    return router
)

def management_router(engine,current_user,authorize,*,require_confirmation=False):
    if type(require_confirmation) is not bool:raise ValueError('Invalid confirmation policy')
    if not isinstance(engine,MeiliEngine) or not callable(current_user) or not callable(authorize):
        raise TypeError("Trusted index and policies required")
    router=APIRouter(prefix="/search/admin")
    headers={"Cache-Control":"private, no-store"}
    def permit(user,action,index,resource):
        return user is not None and sync_call(authorize,user,action,index,resource) is True

    @router.get("/health")
    def health(response:Response,user=Depends(current_user)):
        response.headers.update(headers)
        return search_result(lambda:index_health(engine,user,lambda u,i:permit(u,"health",i,None)),headers=headers)

    @router.get("/tasks/{uid}")
    def task(response:Response,uid:int=Path(ge=0,lt=2**63),user=Depends(current_user)):
        response.headers.update(headers)
        if not permit(user,"task",engine.index,uid):
            raise HTTPException(403,"Search denied",headers=headers)
        return {"task":uid,"status":search_result(lambda:engine.task(uid),headers=headers)}

    @router.post("/delete-documents/preview")
    def preview(data:Deletion,response:Response,user=Depends(current_user)):
        response.headers.update(headers)
        try:
            plan=authorize_deletion(engine,user,data.identities,lambda u,i,k:permit(u,"delete",i,k))
        except PermissionError:raise HTTPException(403,"Search denied",headers=headers) from None
        except ValueError:raise HTTPException(422,"Invalid identifiers",headers=headers) from None
        return {"index":plan["index"],"count":len(plan["identities"]),
                "digest":deletion_digest(engine,plan["identities"])}

    @router.patch("/settings",status_code=202)
    def settings(data:Settings,response:Response,user=Depends(current_user)):
        response.headers.update(headers)
        fields=[*data.searchable,*data.filterable,*data.sortable]
        if any(f not in engine.fields for f in fields) or any(len(v)!=len(set(v)) for v in (data.searchable,data.filterable,data.sortable)):
            raise HTTPException(422,"Invalid fields",headers=headers)
        return {"task":search_result(lambda:configure_index(engine,user,lambda u,i,s:permit(u,"settings",i,s),**data.model_dump()),headers=headers)}
    @router.post("/delete-documents",status_code=202)
    def delete(data:Deletion,response:Response,user=Depends(current_user)):
        from .scout import _key
        response.headers.update(headers)
        try:
            keys=[_key(k) for k in data.identities]
            if len(keys)!=len(set(keys)):raise ValueError("Duplicate identifiers")
        except ValueError:raise HTTPException(422,"Invalid identifiers",headers=headers) from None
        return {"task":search_result(lambda:delete_documents(engine,user,keys,lambda u,i,k:permit(u,"delete",i,k)),headers=headers)}
    return router
