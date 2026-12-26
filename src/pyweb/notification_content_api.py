"""Private notification content access with application-owned authorization."""
from typing import Literal
from fastapi import APIRouter,Depends,HTTPException,Query,Request
from starlette.concurrency import run_in_threadpool
from .http_json_body_strict import strict_json_object
from .fortify import AccountRoute
from .database_notifications import DatabaseNotifications
from .orm_tools import sync_call

def notification_content_router(auth,*,recipient_for,authorize):
    if not all(callable(v) for v in (getattr(auth,"current_user",None),recipient_for,authorize)):raise TypeError("Authentication and policies required")
    store=DatabaseNotifications(auth.db)
    router=APIRouter(prefix="/account/notification-content",route_class=AccountRoute)
    def permit(user,action):
        if user is None:raise HTTPException(403,"Notification access denied")
        recipient=sync_call(recipient_for,user)
        try:store.read_state.identity(recipient,"validation")
        except ValueError:raise HTTPException(403,"Notification access denied") from None
        if sync_call(authorize,user,recipient,action) is not True:raise HTTPException(403,"Notification access denied")
        return recipient

    @router.get("")
    def page(after:str=Query("",max_length=128),limit:int=Query(20,ge=1,le=50),state:Literal["all","read","unread"]="all",topic:str|None=Query(None,max_length=80),user=Depends(auth.current_user)):
        try:return store.page(permit(user,"list"),after=after,limit=limit,state=state,topic=topic)
        except ValueError:raise HTTPException(422,"Invalid notification page") from None

    @router.get("/counts")
    def counts(topic:str|None=Query(None,max_length=80),user=Depends(auth.current_user)):
        try:return store.counts(permit(user,"list"),topic=topic)
        except ValueError:raise HTTPException(422,"Invalid notification topic") from None

    @router.post("/details")
    async def details(request:Request,user=Depends(auth.current_user)):
        recipient=await run_in_threadpool(permit,user,"detail")
        body=await strict_json_object(request,max_bytes=8192,max_depth=3,max_nodes=40)
        if set(body)!={"ids"}:raise HTTPException(422,"Invalid selection")
        try:return {"data":await run_in_threadpool(store.get_many,recipient,body["ids"])}
        except LookupError:raise HTTPException(404,"Notification not found") from None
        except ValueError:raise HTTPException(422,"Invalid notification selection") from None

    @router.get("/detail")
    def detail(notification_id:str=Query(min_length=1,max_length=128),user=Depends(auth.current_user)):
        recipient=permit(user,"detail")
        try:result=store.get(recipient,notification_id)
        except ValueError:raise HTTPException(422,"Invalid notification") from None
        if result is None:raise HTTPException(404,"Notification not found")
        return result
    return router
