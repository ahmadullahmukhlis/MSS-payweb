"""Install standalone personal token APIs and named ability guards explicitly."""
import re
from types import MappingProxyType
from fastapi import Depends, HTTPException, APIRouter, Response
from .personal_tokens import PersonalTokens
from .personal_token_routes import personal_token_router
from .personal_token_lifecycle_api import personal_token_lifecycle_router
from .sanctum import _ability_set
from .fortify import AccountRoute
from .orm_tools import sync_call

class PersonalAccess:
    def __init__(self,service,guards):
        self.service=service
        self._guards=MappingProxyType(dict(guards))
    def names(self):
        return tuple(self._guards)
    def require(self,name):
        if name not in self._guards:raise ValueError("Unknown personal token guard")
        return self._guards[name]

def install_personal_access(app,auth,*,allowed,authorize,guards=None,prefix="/api",lifecycle=True):
    if not isinstance(prefix,str) or (prefix and not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",prefix)):
        raise ValueError("Invalid personal token prefix")
    if type(lifecycle) is not bool:raise ValueError("Invalid lifecycle setting")
    if not callable(authorize):raise TypeError("Explicit token policy required")
    current=getattr(auth,"current_user",None)
    recent=getattr(auth,"recent_user",None)
    if not callable(current) or not callable(recent):
        raise ValueError("Install authentication and recent confirmation first")
    catalog=_ability_set(allowed)
    if guards is None:guards={}
    if not isinstance(guards,dict) or len(guards)>100:raise ValueError("Invalid guard registry")
    validated={}
    for name,abilities in guards.items():
        if not isinstance(name,str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}",name):
            raise ValueError("Invalid guard name")
        mode="all"
        if isinstance(abilities,dict):
            if set(abilities)!={"mode","abilities"} or abilities["mode"] not in ("all","any"):
                raise ValueError("Invalid guard configuration")
            mode=abilities["mode"]
            abilities=abilities["abilities"]
        selected=_ability_set(abilities)
        if not selected<=catalog:raise ValueError("Unknown guard ability")
        validated[name]=(mode,selected)
    if getattr(app.state,"mss_personal_access",None) is not None:
        raise ValueError("Personal access already installed")
    def policy(user,action,abilities):
        return sync_call(authorize,user,action,abilities) is True
    service=PersonalTokens(auth.db,catalog,policy)
    registry=PersonalAccess(service,{name:(service.require_any if mode=="any" else service.require)(*values) for name,(mode,values) in validated.items()})
    routers=[personal_token_router(service,current,recent)]
    if lifecycle:routers.append(personal_token_lifecycle_router(service,current,recent))
    status=APIRouter(prefix="/account/personal-access",route_class=AccountRoute)
    @status.get("/status")
    def access_status(user=Depends(current)):
        if not policy(user,"list",frozenset()):raise HTTPException(403,"Token listing denied")
        return {"enabled":True,"lifecycle":lifecycle,"abilities":sorted(a for a in catalog if policy(user,"issue",frozenset({a})))}
    routers.append(status)
    for router in routers:app.include_router(router,prefix=prefix)
    app.state.mss_personal_access=registry
    return registry
