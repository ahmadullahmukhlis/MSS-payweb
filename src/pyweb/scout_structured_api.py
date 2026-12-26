"""Opt-in structured search endpoint.

Only explicitly approved filter/sort fields are exposed to callers.
Index hits are candidates; relational scope and soft-delete predicates
remain mandatory. Index attributes should not contain sensitive data.
"""
from fastapi import APIRouter,Depends,HTTPException,Request
from pydantic import BaseModel,ConfigDict,Field,ValidationError
from typing import Literal
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse
from .scout import MeiliEngine
from .database import Model
from .scout_query_options import Filter,Sort,field_catalog,query_options
from .scout_hydration import hydration_search_page
from .scout_search_errors import search_result
from .http_json_body_strict import strict_json_object
from .orm_tools import sync_call

HEADERS={"Cache-Control":"private, no-store"}

class Strict(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)

class FilterInput(Strict):
    field:str
    operator:str
    value:bool|int|float|str|None=None

class SortInput(Strict):
    field:str
    direction:Literal["asc","desc"]="asc"

class SearchInput(Strict):
    q:str=Field(min_length=1,max_length=256)
    limit:int=Field(default=20,ge=1,le=100)
    offset:int=Field(default=0,ge=0,le=10000)
    filters:list[FilterInput|list[FilterInput]]=Field(default_factory=list,max_length=20)
    sort:list[SortInput]=Field(default_factory=list,max_length=10)

def structured_search_router(db,engine,model,current_user,*,scope,project,authorize,filterable=(),sortable=()):
    if not isinstance(engine,MeiliEngine) or not isinstance(model,type) or not issubclass(model,Model):
        raise TypeError("Meilisearch and mapped model required")
    if not all(callable(x) for x in (current_user,scope,project,authorize)):
        raise TypeError("Explicit search policies required")
    allowed_filters=field_catalog(engine.filterable,filterable)
    allowed_sort=field_catalog(engine.sortable,sortable)
    router=APIRouter(prefix="/search")

    @router.post("/structured")
    async def search(request:Request,user=Depends(current_user)):
        if user is None or await run_in_threadpool(sync_call,authorize,user) is not True:
            raise HTTPException(403,"Search denied",headers=HEADERS)
        raw=await strict_json_object(request,max_bytes=32768,max_nodes=2000,max_depth=8)
        try:
            data=SearchInput.model_validate(raw)
            if not data.q.strip() or len(data.q.encode("utf-8"))>1024:raise ValueError()
            filters=tuple(tuple(Filter(**f.model_dump()) for f in row) if isinstance(row,list)
                          else Filter(**row.model_dump()) for row in data.filters)
            sort=tuple(Sort(**s.model_dump()) for s in data.sort)
            query_options(allowed_filters,allowed_sort,filters=filters,sort=sort)
        except (ValidationError,ValueError,UnicodeError):
            raise HTTPException(422,"Invalid structured search",headers=HEADERS) from None
        def perform():
            return search_result(lambda:hydration_search_page(db,engine,model,user,data.q,
                scope=scope,project=project,limit=data.limit,offset=data.offset,filters=filters,sort=sort),headers=HEADERS)
        page=await run_in_threadpool(perform)
        return JSONResponse({"items":page["data"],"limit":page["limit"],"offset":page["offset"],
                             "next_offset":page["next_offset"],"returned":page["returned"]},headers=HEADERS)
    return router
