"""Authenticated read-state endpoints; deleting read rows also cascades to optional database notification content."""
from datetime import datetime,timezone
from typing import Annotated,Literal
from fastapi import APIRouter,Depends,HTTPException,Query
from pydantic import BaseModel,ConfigDict,Field
from .fortify import AccountRoute
from .notification_read_state import InboxReadStore,inbox_page,inbox_mark_exact,inbox_delete_read,inbox_snapshot,inbox_mark_unread_exact
from .orm_tools import sync_call

Identifier=Annotated[str,Field(min_length=1,max_length=128)]
class Selection(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    ids:list[Identifier]=Field(min_length=1,max_length=100)
class ConfirmedSelection(Selection):
    confirmed:bool

def notification_inbox_router(auth,*,recipient_for,authorize):
    if not callable(recipient_for) or not callable(authorize):raise TypeError("Explicit recipient resolver and policy required")
    if not callable(getattr(auth,"current_user",None)):raise TypeError("Authentication required")
    store=InboxReadStore(auth.db)
    router=APIRouter(prefix="/account/notifications",route_class=AccountRoute)
    def permit(user,action):
        recipient=sync_call(recipient_for,user)
        try:store.identity(recipient,"validation")
        except ValueError:raise HTTPException(403,"Inbox denied") from None
        if sync_call(authorize,user,recipient,action) is not True:raise HTTPException(403,"Inbox denied")
        return recipient
    def selection(recipient,ids):
        try:return store.validate_selection(recipient,ids)
        except ValueError:raise HTTPException(422,"Invalid notification selection") from None
    @router.get("")
    def page(state:Literal["all","read","unread"]="all",after:str=Query("",max_length=128),limit:int=Query(20,ge=1,le=100),user=Depends(auth.current_user)):
        recipient=permit(user,"list")
        return inbox_page(store,recipient,after=after,limit=limit,unread=None if state=="all" else state=="unread")
    @router.get("/snapshot")
    def snapshot(state:Literal["all","read","unread"]="all",after:str=Query("",max_length=128),limit:int=Query(20,ge=1,le=100),user=Depends(auth.current_user)):
        recipient=permit(user,"list")
        if sync_call(authorize,user,recipient,"counts") is not True:raise HTTPException(403,"Inbox denied")
        try:return inbox_snapshot(store,recipient,after=after,limit=limit,unread=None if state=="all" else state=="unread")
        except ValueError:raise HTTPException(422,"Invalid cursor") from None
    @router.get("/counts")
    def counts(user=Depends(auth.current_user)):
        return store.inbox_counts(permit(user,"counts"))
    @router.post("/read")
    def read(data:Selection,user=Depends(auth.current_user)):
        recipient=permit(user,"read");ids=selection(recipient,data.ids)
        try:return {"changed":inbox_mark_exact(store,recipient,ids,datetime.now(timezone.utc))}
        except LookupError:raise HTTPException(409,"Unread selection changed") from None
    @router.post("/unread")
    def unread(data:Selection,user=Depends(auth.current_user)):
        recipient=permit(user,"unread");ids=selection(recipient,data.ids)
        try:return {"changed":inbox_mark_unread_exact(store,recipient,ids)}
        except LookupError:raise HTTPException(409,"Read selection changed") from None
    @router.post("/delete-read")
    def remove(data:ConfirmedSelection,user=Depends(auth.current_user)):
        recipient=permit(user,"delete");ids=selection(recipient,data.ids)
        if data.confirmed is not True:raise HTTPException(403,"Confirmation required")
        try:return {"removed":inbox_delete_read(store,recipient,ids,actor=user,authorize=lambda actor,target:target==recipient,confirmed=True)}
        except LookupError:raise HTTPException(409,"Read selection changed") from None
    return router

def install_notification_inbox(app,auth,*,recipient_for,authorize,prefix="/api"):
    import re
    if not isinstance(prefix,str) or (prefix and not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",prefix)):raise ValueError("Invalid inbox prefix")
    previous=getattr(app.state,"mss_notification_inbox",None)
    configuration=(auth,recipient_for,authorize,prefix)
    if previous is not None:
        if previous!=configuration:raise ValueError("Inbox configuration changed")
        return False
    app.include_router(notification_inbox_router(auth,recipient_for=recipient_for,authorize=authorize),prefix=prefix)
    app.state.mss_notification_inbox=configuration
    return True
