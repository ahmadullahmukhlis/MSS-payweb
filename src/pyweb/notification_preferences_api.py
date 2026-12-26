"""Notification preferences endpoints using an application-owned atomic CAS adapter."""
from typing import Annotated
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,ConfigDict,Field
from .strict_account_json_route import strict_account_json_route
from .notification_preference_policy import NotificationPreferences,preference_digest,preference_patch,preference_patch_preview
from .orm_tools import sync_call

Name=Annotated[str,Field(min_length=1,max_length=80,pattern=r"^[A-Za-z0-9_.:-]+$")]
class PreferencePatch(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    channels:dict[Name,bool]=Field(default_factory=dict,max_length=100)
    topics:dict[Name,bool]=Field(default_factory=dict,max_length=100)
class ConfirmedPatch(PreferencePatch):
    expected:str=Field(pattern=r"^[a-f0-9]{64}$",min_length=64,max_length=64)
    confirmed:bool

def notification_preferences_router(auth,*,recipient_for,load,save,authorize,policy_for,channels,topics):
    if not all(callable(v) for v in (getattr(auth,"current_user",None),recipient_for,load,save,authorize,policy_for)):
        raise TypeError("Explicit preference callbacks required")
    import re
    for collection in (channels,topics):
        if not isinstance(collection,(list,tuple)) or len(collection)>100 or any(not isinstance(v,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,80}",v) for v in collection) or len(set(collection))!=len(collection):
            raise ValueError("Invalid preference catalog")
    allowed_channels=frozenset(channels);allowed_topics=frozenset(topics)
    router=APIRouter(prefix="/account/notification-preferences",route_class=strict_account_json_route(max_bytes=32768,max_depth=4,max_nodes=450))
    def current(user,action):
        if user is None:raise HTTPException(403,"Preferences denied")
        recipient=sync_call(recipient_for,user)
        if not isinstance(recipient,str) or not 1<=len(recipient)<=128 or any(ord(c)<32 for c in recipient) or sync_call(authorize,user,recipient,action) is not True:
            raise HTTPException(403,"Preferences denied")
        values=sync_call(load,recipient);policy=sync_call(policy_for,user,recipient)
        if not isinstance(values,NotificationPreferences) or not isinstance(policy,NotificationPreferences):
            raise TypeError("Invalid preference adapter")
        return recipient,values,policy

    def snapshot(values,policy):
        return {"preferences":values.as_dict(),"effective":values.restrict(policy).as_dict(),"version":preference_digest(values),
            "channels":sorted(allowed_channels),"topics":sorted(allowed_topics)}

    def proposed(data,values,policy):
        if not (data.channels or data.topics) or not data.channels.keys()<=allowed_channels or not data.topics.keys()<=allowed_topics:
            raise HTTPException(422,"Invalid preference changes")
        updated=preference_patch(values,channels=data.channels,topics=data.topics)
        if any(enabled and name not in policy.enabled for name,enabled in data.channels.items()) or any(not muted and name in policy.muted_topics for name,muted in data.topics.items()):
            raise HTTPException(403,"Preference exceeds policy")
        return updated

    @router.get("")
    def get(user=Depends(auth.current_user)):
        _,values,policy=current(user,"read")
        return snapshot(values,policy)

    @router.post("/preview")
    def preview(data:PreferencePatch,user=Depends(auth.current_user)):
        _,values,policy=current(user,"write")
        updated=proposed(data,values,policy)
        return {**preference_patch_preview(values,channels=data.channels,topics=data.topics),"effective":updated.restrict(policy).as_dict()}

    @router.post("/update")
    def update(data:ConfirmedPatch,user=Depends(auth.current_user)):
        recipient,values,policy=current(user,"write")
        if data.confirmed is not True:raise HTTPException(403,"Confirmation required")
        if preference_digest(values)!=data.expected:raise HTTPException(409,"Preferences changed")
        updated=proposed(data,values,policy)
        # Application adapter must compare expected and persist atomically.
        if sync_call(save,recipient,data.expected,updated.as_dict()) is not True:raise HTTPException(409,"Preferences changed")
        return snapshot(updated,policy)
    return router
