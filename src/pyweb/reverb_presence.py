"""HTTP presence lifecycle with server-generated connection identity."""
import secrets,re
from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,ConfigDict,Field
from .broadcast_shared_presence import Presence
from .redis_broadcast import NAME
class Connection(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    connection:str=Field(pattern=r"^[a-f0-9]{32}$")
def presence_router(service,current_user,subject_for,*,ttl=60):
    if not isinstance(service,Presence) or not callable(subject_for) or type(ttl) is not int or not 10<=ttl<=300:raise ValueError("Invalid presence configuration")
    router=APIRouter(prefix="/broadcast/presence")
    def subject(user,channel):
        if not NAME.fullmatch(channel):raise HTTPException(404,"Unknown channel")
        value=subject_for(user)
        if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,160}",value) or service.authorize(user,channel,value) is not True:raise HTTPException(403,"Presence denied")
        return value
    def touch(user,channel,conn):
        sub=subject(user,channel)
        try:service.join(user,channel,conn,sub,ttl=ttl)
        except PermissionError:raise HTTPException(403,"Presence denied") from None
    @router.post("/{channel}",status_code=201)
    def join(channel:str,response:Response,user=Depends(current_user)):
        conn=secrets.token_hex(16);touch(user,channel,conn)
        response.headers["Cache-Control"]="no-store"
        return {"connection":conn,"expires_in":ttl}
    @router.put("/{channel}")
    def heartbeat(channel:str,data:Connection,response:Response,user=Depends(current_user)):
        sub=subject(user,channel)
        try:
            renewed=service.renew(user,channel,data.connection,sub,ttl=ttl)
        except PermissionError:
            raise HTTPException(403,"Presence denied") from None
        if not renewed:
            raise HTTPException(403,"Presence denied",headers={"Cache-Control":"no-store"})
        response.headers["Cache-Control"]="no-store"
        return {"expires_in":ttl}
    @router.delete("/{channel}",status_code=204)
    def leave(channel:str,data:Connection,user=Depends(current_user)):
        sub=subject_for(user)
        if not NAME.fullmatch(channel) or not isinstance(sub,str):raise HTTPException(404,"Unknown membership")
        service.leave(channel,data.connection,sub)
        return Response(status_code=204,headers={"Cache-Control":"no-store"})
    @router.get("/{channel}")
    def members(channel:str,response:Response,user=Depends(current_user)):
        sub=subject(user,channel);response.headers["Cache-Control"]="no-store"
        return {"members":service.members(user,channel,sub)}
    return router
