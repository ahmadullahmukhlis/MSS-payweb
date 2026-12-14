"""Opt-in presence reports using authenticated server-derived subjects."""
from fastapi import APIRouter,Depends,HTTPException,Query,Response
from .broadcast_shared_presence import Presence
from .reverb_member_pages import member_page
from .reverb_presence_count import presence_count

def reports_router(service,current_user,subject_for):
    if not isinstance(service,Presence) or not callable(current_user) or not callable(subject_for):
        raise TypeError("Trusted presence service and identity resolvers required")
    router=APIRouter(prefix="/broadcast/presence-reports")
    headers={"Cache-Control":"private, no-store"}
    def run(response,user,fn):
        response.headers.update(headers)
        if user is None:raise HTTPException(401,"Authentication required",headers=headers)
        try:return fn(subject_for(user))
        except PermissionError:raise HTTPException(403,"Presence denied",headers=headers) from None
        except ValueError:raise HTTPException(422,"Invalid report",headers=headers) from None
    @router.get("/{channel}/members")
    def members(channel:str,response:Response,after:str|None=Query(None,max_length=160),limit:int=Query(100,ge=1,le=500),user=Depends(current_user)):
        return run(response,user,lambda subject:member_page(service,user,channel,subject,after=after,limit=limit))
    @router.get("/{channel}/count")
    def count(channel:str,response:Response,user=Depends(current_user)):
        return run(response,user,lambda subject:presence_count(service,user,channel,subject))
    return router
