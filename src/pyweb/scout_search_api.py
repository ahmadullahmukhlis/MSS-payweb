"""Expose hydrated search results under a trusted application policy."""
from fastapi import APIRouter,Depends,HTTPException,Query,Response
from .scout_hydration import search_models,hydration_search_page
from .orm_tools import sync_call
from .scout_search_errors import search_result
from .scout import MeiliEngine
from .scout_collection_engine import CollectionEngine
from .database import Model

def search_router(db,engine,model,current_user,*,scope,project,authorize,continuation=False):
    if not isinstance(engine,(MeiliEngine,CollectionEngine)) or not isinstance(model,type) or not issubclass(model,Model):
        raise TypeError("Search engine and model required")
    if not all(callable(x) for x in (current_user,scope,project,authorize)):
        raise TypeError("Explicit search policies required")
    if type(continuation) is not bool:raise ValueError("Invalid continuation option")
    router=APIRouter(prefix="/search")
    @router.get("")
    def search(response:Response,q:str=Query(min_length=1,max_length=256),
               limit:int=Query(20,ge=1,le=100),offset:int=Query(0,ge=0,le=10000),
               user=Depends(current_user)):
        headers={"Cache-Control":"private, no-store"}
        if user is None or sync_call(authorize,user) is not True:
            raise HTTPException(403,"Search denied",headers=headers)
        if not q.strip() or len(q.encode())>1024:
            raise HTTPException(422,"Invalid search query",headers=headers)
        response.headers.update(headers)
        if continuation:
            page=search_result(lambda:hydration_search_page(db,engine,model,user,q,scope=scope,project=project,limit=limit,offset=offset),headers=headers)
            return {"items":page["data"],"limit":limit,"offset":offset,
                    "next_offset":page["next_offset"],"returned":page["returned"]}
        items=search_result(lambda:search_models(db,engine,model,user,q,scope=scope,project=project,limit=limit,offset=offset),headers=headers)
        return {"items":items,"limit":limit,"offset":offset}
    return router
