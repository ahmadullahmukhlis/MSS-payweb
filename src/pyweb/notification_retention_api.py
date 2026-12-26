"""Opt-in authenticated retention API; deletes only a reviewed read-content selection."""
from datetime import datetime,timezone
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,ConfigDict,Field
from .strict_account_json_route import strict_account_json_route
from .notification_read_state import InboxReadStore
from .notification_content_retention import preview_read_retention,prune_read_retention
from .orm_tools import sync_call

class RetentionSelection(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    cutoff:int=Field(ge=0,le=253402300799)
    limit:int=Field(default=50,ge=1,le=100)

class RetentionCommit(RetentionSelection):
    version:str=Field(pattern=r"^[a-f0-9]{64}$",min_length=64,max_length=64)
    confirmed:bool

def notification_retention_router(auth,*,recipient_for,authorize,min_age_seconds=86400,clock=None):
    if not all(callable(fn) for fn in (getattr(auth,"current_user",None),recipient_for,authorize)):
        raise TypeError("Explicit authentication and retention policy required")
    if type(min_age_seconds) is not int or not 0<=min_age_seconds<=315360000:
        raise ValueError("Invalid retention age")
    if clock is not None and not callable(clock):raise TypeError("Expected retention clock")
    clock=clock or (lambda:datetime.now(timezone.utc))
    store=InboxReadStore(auth.db)
    router=APIRouter(prefix="/account/notification-retention",route_class=strict_account_json_route(max_bytes=2048,max_depth=3,max_nodes=20))

    def scope(user,data):
        if user is None:raise HTTPException(403,"Retention denied")
        recipient=sync_call(recipient_for,user)
        try:store.identity(recipient,"validation")
        except ValueError:raise HTTPException(403,"Retention denied") from None
        now=sync_call(clock)
        stamp=store.timestamp(now)
        if data.cutoff>stamp-min_age_seconds:raise HTTPException(422,"Cutoff exceeds retention policy")
        return recipient,datetime.fromtimestamp(data.cutoff,timezone.utc)

    @router.post("/preview")
    def preview(data:RetentionSelection,user=Depends(auth.current_user)):
        recipient,cutoff=scope(user,data)
        try:return preview_read_retention(store,recipient,cutoff,actor=user,authorize=authorize,limit=data.limit)
        except PermissionError:raise HTTPException(403,"Retention denied") from None
        except ValueError:raise HTTPException(422,"Invalid retention selection") from None

    @router.post("/prune")
    def prune(data:RetentionCommit,user=Depends(auth.current_user)):
        recipient,cutoff=scope(user,data)
        if data.confirmed is not True:raise HTTPException(403,"Confirmation required")
        try:return prune_read_retention(store,recipient,cutoff,actor=user,authorize=authorize,limit=data.limit,expected=data.version,confirmed=True)
        except PermissionError:raise HTTPException(403,"Retention denied") from None
        except LookupError:raise HTTPException(409,"Retention selection changed") from None
        except ValueError:raise HTTPException(422,"Invalid retention selection") from None
    return router

def install_notification_retention(app,auth,*,recipient_for,authorize,min_age_seconds=86400,prefix="/api",clock=None):
    import re
    if not isinstance(prefix,str) or (prefix and not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",prefix)):
        raise ValueError("Invalid retention prefix")
    configuration=(auth,recipient_for,authorize,min_age_seconds,prefix,clock)
    previous=getattr(app.state,"mss_notification_retention",None)
    if previous is not None:
        if previous!=configuration:raise ValueError("Notification retention configuration changed")
        return False
    app.include_router(notification_retention_router(auth,recipient_for=recipient_for,authorize=authorize,min_age_seconds=min_age_seconds,clock=clock),prefix=prefix)
    app.state.mss_notification_retention=configuration
    return True
