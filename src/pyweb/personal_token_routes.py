"""Session-protected management of standalone personal credentials."""
from fastapi import APIRouter,Depends,HTTPException,Query,Response,Path
from typing import Annotated
from pydantic import BaseModel,ConfigDict,Field,field_validator
from .personal_tokens import PersonalTokens
from .fortify import AccountRoute
from .orm_tools import sync_call

class TokenRoute(AccountRoute):
    """Preserve the original no-store header and vary by credentials."""
    def get_route_handler(self):
        handler=super().get_route_handler()
        async def handle(request):
            response=await handler(request)
            response.headers["Cache-Control"]="no-store"
            response.headers.add_vary_header("Authorization, Cookie")
            return response
        return handle

Ability=Annotated[str,Field(pattern=r"^[a-z][a-z0-9:_-]{0,79}$")]

class Issue(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    name:str=Field(min_length=1,max_length=80)
    abilities:list[Ability]=Field(min_length=1,max_length=100)
    ttl:int=Field(default=86400,ge=1,le=31536000)

    @field_validator("abilities")
    @classmethod
    def unique_abilities(cls,values):
        if len(set(values))!=len(values):raise ValueError("Duplicate abilities")
        return values

    @field_validator("name")
    @classmethod
    def visible_name(cls,value):
        if not value.strip() or any(ord(c)<32 or ord(c)==127 for c in value):raise ValueError("Invalid token name")
        return value

def personal_token_router(service,current_user,recent_user):
    if not isinstance(service,PersonalTokens) or not callable(current_user) or not callable(recent_user):raise TypeError("Token service, authentication and recent-authentication dependencies required")
    router=APIRouter(prefix="/account/personal-tokens",tags=["personal-tokens"],route_class=TokenRoute)
    @router.get("/abilities")
    def abilities(response:Response,user=Depends(current_user)):
        response.headers["Cache-Control"]="no-store"
        if sync_call(service.authorize,user,"list",frozenset()) is not True:
            raise HTTPException(403,"Token listing denied")
        return {"abilities":sorted(a for a in service.allowed if sync_call(service.authorize,user,"issue",frozenset([a])) is True)}
    @router.post("",status_code=201)
    def issue(data:Issue,response:Response,user=Depends(recent_user)):
        response.headers["Cache-Control"]="no-store"
        try:return service.issue(user,data.name,data.abilities,ttl=data.ttl)
        except PermissionError:raise HTTPException(403,"Token issuance denied",headers={"Cache-Control":"no-store"}) from None
        except ValueError:raise HTTPException(422,"Invalid token options") from None
    @router.get("")
    def listing(response:Response,after:str=Query("",max_length=32,pattern=r"^(?:[a-f0-9]{32})?$"),limit:int=Query(20,ge=1,le=100),user=Depends(current_user)):
        response.headers["Cache-Control"]="no-store"
        try:return service.listing(user,after=after,limit=limit)
        except PermissionError:raise HTTPException(403,"Token listing denied") from None
        except ValueError:raise HTTPException(422,"Invalid cursor") from None
    @router.delete("/{identity}",status_code=204)
    def revoke(identity:str=Path(pattern=r"^[a-f0-9]{32}$"),user=Depends(recent_user)):
        try:
            if not service.revoke(user,identity):raise HTTPException(404,"Token unavailable")
        except PermissionError:raise HTTPException(403,"Token revocation denied") from None
        return Response(status_code=204,headers={"Cache-Control":"no-store"})
    return router
