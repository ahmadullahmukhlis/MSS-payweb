"""Explicit index administration with per-document and settings policies."""
from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,ConfigDict,Field
from .scout import MeiliEngine
from .scout_settings import configure_index
from .scout_delete_batch import delete_documents
from .scout_search_errors import search_result
class Settings(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    searchable:list[str]=Field(min_length=1,max_length=64)
    filterable:list[str]=Field(default_factory=list,max_length=64)
    sortable:list[str]=Field(default_factory=list,max_length=64)
class Deletion(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    identities:list[str]=Field(min_length=1,max_length=500)
def management_router(engine,current_user,authorize):
    if not isinstance(engine,MeiliEngine) or not callable(current_user) or not callable(authorize):
        raise TypeError("Trusted index and policies required")
    router=APIRouter(prefix="/search/admin")
    headers={"Cache-Control":"private, no-store"}
    @router.patch("/settings",status_code=202)
    def settings(data:Settings,response:Response,user=Depends(current_user)):
        response.headers.update(headers)
        fields=[*data.searchable,*data.filterable,*data.sortable]
        if any(f not in engine.fields for f in fields) or any(len(v)!=len(set(v)) for v in (data.searchable,data.filterable,data.sortable)):
            raise HTTPException(422,"Invalid fields",headers=headers)
        return {"task":search_result(lambda:configure_index(engine,user,lambda u,i,s:authorize(u,"settings",i,s),**data.model_dump()),headers=headers)}
    @router.post("/delete-documents",status_code=202)
    def delete(data:Deletion,response:Response,user=Depends(current_user)):
        from .scout import _key
        response.headers.update(headers)
        try:
            keys=[_key(k) for k in data.identities]
            if len(keys)!=len(set(keys)):raise ValueError("Duplicate identifiers")
        except ValueError:raise HTTPException(422,"Invalid identifiers",headers=headers) from None
        return {"task":search_result(lambda:delete_documents(engine,user,keys,lambda u,i,k:authorize(u,"delete",i,k)),headers=headers)}
    return router
