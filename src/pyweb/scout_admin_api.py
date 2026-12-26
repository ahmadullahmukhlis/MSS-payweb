"""Private Scout index administration and task observation.

Review checks drift before submitting an asynchronous settings update. It
is NOT an atomic provider compare-and-set; serialize writers externally.
The provider must already have explicit, non-wildcard index settings.
"""
from copy import deepcopy
from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,ConfigDict,Field
from .scout import MeiliEngine
from .scout_settings import read_index_settings,settings_document,settings_plan,settings_verify,configure_index
from .scout_task_batch import task_selection,task_statuses
from .orm_tools import sync_call
import httpx

HEADERS={"Cache-Control":"private, no-store"}

class Strict(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)

class Settings(Strict):
    searchable:list[str]=Field(min_length=1,max_length=64)
    filterable:list[str]=Field(default_factory=list,max_length=64)
    sortable:list[str]=Field(default_factory=list,max_length=64)

class Apply(Settings):
    expected:str=Field(pattern=r"^[a-f0-9]{64}$")
    target:str=Field(pattern=r"^[a-f0-9]{64}$")
    confirmed:bool

class Tasks(Strict):
    identities:list[int]=Field(min_length=1,max_length=100)

def scout_admin_router(engine,current_user,authorize):
    if not isinstance(engine,MeiliEngine) or not callable(current_user) or not callable(authorize):
        raise TypeError("Search engine and trusted policies required")
    router=APIRouter(prefix="/search/admin")

    def permit(user,action,value=None):
        return user is not None and sync_call(authorize,user,engine.index,action,deepcopy(value)) is True

    def admit(user,action,value=None):
        if not permit(user,action,value):raise HTTPException(403,"Search administration denied",headers=HEADERS)

    def run(response,fn):
        response.headers.update(HEADERS)
        try:return fn()
        except PermissionError:raise HTTPException(403,"Search administration denied",headers=HEADERS) from None
        except httpx.TimeoutException:raise HTTPException(504,"Search provider timed out",headers=HEADERS) from None
        except (httpx.HTTPError,ValueError,TypeError,KeyError):raise HTTPException(502,"Search provider unavailable",headers=HEADERS) from None

    def current(user):
        return read_index_settings(engine,user,lambda a,i:permit(a,"settings-read"))

    def document(data):
        try:return settings_document(engine.fields,searchable=data.searchable,filterable=data.filterable,sortable=data.sortable)
        except ValueError:raise HTTPException(422,"Invalid index settings",headers=HEADERS) from None

    @router.get("/settings")
    def read(response:Response,user=Depends(current_user)):
        return run(response,lambda:current(user))

    @router.post("/settings/review")
    def review(data:Settings,response:Response,user=Depends(current_user)):
        target=document(data)
        admit(user,"settings-review",target)
        return run(response,lambda:settings_plan(engine.fields,current(user),target))

    @router.post("/settings/apply",status_code=202)
    def apply(data:Apply,response:Response,user=Depends(current_user)):
        target=document(data)
        admit(user,"settings-write",target)
        if data.confirmed is not True:raise HTTPException(403,"Confirmation required",headers=HEADERS)
        if not settings_verify(engine.fields,target,data.target):raise HTTPException(422,"Settings plan mismatch",headers=HEADERS)
        def submit():
            before=current(user)
            if not settings_verify(engine.fields,before,data.expected):
                raise HTTPException(409,"Index settings changed",headers=HEADERS)
            if before==target:return {"task":None,"submitted":False}
            task=configure_index(engine,user,lambda a,i,d:permit(a,"settings-write",d),
                searchable=target["searchableAttributes"],filterable=target["filterableAttributes"],sortable=target["sortableAttributes"])
            return {"task":task,"submitted":True}
        return run(response,submit)

    @router.post("/tasks/status")
    def statuses(data:Tasks,response:Response,user=Depends(current_user)):
        try:ids=task_selection(data.identities)
        except ValueError:raise HTTPException(422,"Invalid task selection",headers=HEADERS) from None
        return run(response,lambda:task_statuses(engine,user,lambda a,i,t:permit(a,"task-read",t),ids))
    return router
