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

def _distinct_abilities(values):
    if not isinstance(values,(list,tuple,set,frozenset)):
        raise ValueError("Explicit ability inventory required")
    catalog=_ability_set(values)
    if len(catalog)!=len(values):raise ValueError("Duplicate abilities")
    return catalog

def _configuration(allowed,guards):
    catalog=_distinct_abilities(allowed)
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
        selected=_distinct_abilities(abilities)
        if not selected<=catalog:raise ValueError("Unknown guard ability")
        validated[name]=(mode,selected)
    return catalog,validated

def _signature(auth,abilities,authorize,prefix,lifecycle,guards):
    catalog,validated=_configuration(abilities,guards)
    return (auth,authorize,prefix,lifecycle,catalog,tuple(sorted(validated.items())))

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
    catalog,validated=_configuration(allowed,guards)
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


import os
from importlib import import_module

def install_personal_tokens(app,auth,*,abilities,authorize,prefix="/api",lifecycle=False,guards=None):
    if not callable(getattr(auth,"recent_user",None)):
        raise RuntimeError("Install Fortify recent authentication before personal tokens")
    if not callable(authorize):raise TypeError("Explicit authorization callback required")
    if not isinstance(abilities,(list,tuple,set,frozenset)) or not 1<=len(abilities)<=100:
        raise ValueError("Explicit ability catalog required")
    if not isinstance(prefix,str) or not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",prefix):
        raise ValueError("Invalid API prefix")
    if type(lifecycle) is not bool:raise ValueError("Invalid lifecycle configuration")
    config=_signature(auth,abilities,authorize,prefix,lifecycle,guards)
    existing=getattr(app.state,"mss_personal_tokens",None)
    if existing is not None:
        if getattr(existing,"_installed_auth",None) is not auth:raise RuntimeError("Personal tokens already installed for a different authentication service")
        if getattr(existing,"_installed_configuration",None)!=config:raise ValueError("Personal token configuration changed after installation")
        return existing
    registry=install_personal_access(app,auth,allowed=abilities,authorize=authorize,prefix=prefix,lifecycle=lifecycle,guards=guards)
    service=registry.service
    service._installed_configuration=config
    service._installed_auth=auth
    service._installed_lifecycle=lifecycle
    app.state.mss_personal_tokens=service
    return service

def install_personal_tokens_from_env(app,auth,*,environ=None):
    import json
    env=os.environ if environ is None else environ
    def flag(key):
        value=env.get(key,"false")
        if not isinstance(value,str) or value.lower() not in ("true","false"):
            raise ValueError("Invalid "+key)
        return value.lower()=="true"
    enabled=flag("PYWEB_PERSONAL_TOKENS")
    if not enabled:
        if getattr(app.state,"mss_personal_tokens",None) is not None:
            raise ValueError("Personal tokens cannot be disabled after installation")
        return None
    lifecycle=flag("PYWEB_PERSONAL_TOKEN_LIFECYCLE")
    raw=env.get("PYWEB_PERSONAL_TOKEN_ABILITIES","")
    if not isinstance(raw,str) or len(raw)>8100:raise ValueError("Invalid ability inventory")
    abilities=[part.strip() for part in raw.split(",")]
    _distinct_abilities(abilities)
    policy=env.get("PYWEB_PERSONAL_TOKEN_POLICY","")
    if not isinstance(policy,str) or not re.fullmatch(r"app(?:\.[A-Za-z_][A-Za-z0-9_]*)+:[A-Za-z_][A-Za-z0-9_]*",policy):
        raise ValueError("Configure application policy as app.module:function")
    raw_guards=env.get("PYWEB_PERSONAL_TOKEN_GUARDS","{}")
    if not isinstance(raw_guards,str) or len(raw_guards)>65536:raise ValueError("Invalid guard registry")
    def unique(pairs):
        result={}
        for key,value in pairs:
            if key in result:raise ValueError("Duplicate guard configuration key")
            result[key]=value
        return result
    try:guards=json.loads(raw_guards,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise ValueError("Invalid guard registry") from None
    if not isinstance(guards,dict):raise ValueError("Invalid guard registry")
    _configuration(abilities,guards)
    prefix=env.get("PYWEB_PERSONAL_TOKEN_PREFIX","/api")
    module,name=policy.split(":")
    authorize=getattr(import_module(module),name)
    return install_personal_tokens(app,auth,abilities=abilities,authorize=authorize,lifecycle=lifecycle,guards=guards,prefix=prefix)
