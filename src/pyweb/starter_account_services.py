"""Opt-in generated starter account services and authenticated capability discovery."""
from dataclasses import dataclass
import os
import re
from fastapi import APIRouter,Depends
from .fortify import AccountRoute
from .authorization_install import install_authorization
from .account_security_api import install_account_security

@dataclass(frozen=True)
class AccountServices:
    access:bool=False
    security:bool=False
    discovery:bool=False
    def __post_init__(self):
        if any(type(v) is not bool for v in (self.access,self.security,self.discovery)):
            raise ValueError("Invalid account service flags")
    @classmethod
    def from_env(cls,environ=None):
        env=os.environ if environ is None else environ
        def flag(name):
            value=env.get(name,"false")
            if not isinstance(value,str) or value.lower() not in ("true","false"):
                raise ValueError("Invalid "+name+" setting")
            return value.lower()=="true"
        return cls(flag("PYWEB_ACCOUNT_ACCESS"),flag("PYWEB_ACCOUNT_SECURITY"),flag("PYWEB_ACCOUNT_DISCOVERY"))

def installed_capabilities(app):
    state=app.state
    return {
        "fortify":bool(getattr(state,"mss_fortify_installed",False)),
        "access":bool(getattr(state,"mss_authorization_installed",False)),
        "security":bool(getattr(state,"mss_account_security_installed",False)),
        "teams":bool(getattr(state,"mss_jetstream_installed",False) or getattr(state,"mss_teams_installed",False)),
        "profile_photos":bool(getattr(state,"mss_profile_photos_installed",False)),
        "personal_tokens":getattr(state,"mss_personal_access",None) is not None,
        "account_deletion":bool(getattr(state,"mss_account_deletion_installed",False)),
    }

def install_starter_account_services(app,auth,*,settings=None,prefix="/api"):
    settings=AccountServices.from_env() if settings is None else settings
    if not isinstance(settings,AccountServices):raise TypeError("Expected account service settings")
    if not isinstance(prefix,str) or (prefix and not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",prefix)):
        raise ValueError("Invalid account service prefix")
    if not callable(getattr(auth,"current_user",None)):raise TypeError("Authenticated resolver required")
    if settings.security and not callable(getattr(auth,"recent_user",None)):
        raise ValueError("Install Fortify before account security")
    if settings.access:
        install_authorization(app,auth,prefix=prefix)
    if settings.security:
        install_account_security(app,auth,prefix=prefix)
    if settings.discovery and not getattr(app.state,"mss_account_discovery_installed",False):
        router=APIRouter(prefix="/account",route_class=AccountRoute)
        @router.get("/capabilities")
        def capabilities(user=Depends(auth.current_user)):
            # Report installed modules only, never administrative permissions,
            # user data, signing keys, or environment configuration.
            return installed_capabilities(app)
        app.include_router(router,prefix=prefix)
        app.state.mss_account_discovery_installed=True
    return installed_capabilities(app)
