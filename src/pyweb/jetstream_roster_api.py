"""Paginated team roster endpoints with existing membership and owner policies."""
from fastapi import APIRouter,Depends,HTTPException,Query,Response
from .teams import Teams
from .jetstream_member_pages import member_page
from .jetstream_invite_inventory import pending_invites

def roster_router(service,current_user):
    if not isinstance(service,Teams) or not callable(current_user):raise TypeError("Team service and trusted resolver required")
    router=APIRouter(prefix="/account/team-roster")
    headers={"Cache-Control":"private, no-store"}
    def uid(user):
        value=user.get("id") if isinstance(user,dict) else None
        if type(value) is not int or not 1<=value<2**63:raise HTTPException(401,"Authentication required",headers=headers)
        return value
    def run(response,fn):
        response.headers.update(headers)
        try:return fn()
        except ValueError:raise HTTPException(422,"Invalid page",headers=headers) from None
        except HTTPException as exc:raise HTTPException(exc.status_code,exc.detail,headers={**(exc.headers or {}),**headers}) from None
    @router.get("/{team_id}/members")
    def members(team_id:int,response:Response,after:int=Query(0,ge=0,lt=2**63),limit:int=Query(100,ge=1,le=100),user=Depends(current_user)):
        return run(response,lambda:member_page(service,uid(user),team_id,after=after,limit=limit))
    @router.get("/{team_id}/invitations")
    def invitations(team_id:int,response:Response,after:str|None=Query(None,max_length=254),limit:int=Query(50,ge=1,le=100),user=Depends(current_user)):
        return run(response,lambda:pending_invites(service,uid(user),team_id,after=after,limit=limit))
    return router
