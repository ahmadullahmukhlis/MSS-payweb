"""Opt-in Jetstream team, active-team and roster API installation."""
from dataclasses import dataclass
import os
import re
from .teams import Teams
from .team_routes import team_router
from .jetstream import active_team_router
from .jetstream_roster_api import roster_router
from .password_recovery import smtp_delivery_from_env
from .jetstream_retention_api import retention_router

def _prefix(value):
    if not isinstance(value,str) or (value and not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",value)):
        raise ValueError("Invalid Jetstream API prefix")
    return value

@dataclass(frozen=True)
class JetstreamSettings:
    enabled:bool=False
    legacy_enabled:bool=False
    retention:bool=False
    prefix:str="/api"

    def __post_init__(self):
        if any(type(value) is not bool for value in (self.enabled,self.legacy_enabled,self.retention)):
            raise ValueError("Invalid Jetstream flags")
        _prefix(self.prefix)
        if self.retention and not (self.enabled or self.legacy_enabled):
            raise ValueError("Invitation retention requires teams")

    @classmethod
    def from_env(cls,environ=None):
        env=os.environ if environ is None else environ
        def flag(key):
            value=env.get(key,"false")
            if not isinstance(value,str) or value.lower() not in ("true","false"):
                raise ValueError("Invalid "+key)
            return value.lower()=="true"
        return cls(flag("PYWEB_JETSTREAM_TEAMS"),flag("PYWEB_TEAMS"),
                   flag("PYWEB_JETSTREAM_INVITE_RETENTION"),env.get("PYWEB_JETSTREAM_API_PREFIX","/api"))

def install_jetstream(app,auth,*,deliver=None,prefix="/api",retention=False):
    if type(retention) is not bool:raise ValueError("Invalid retention setting")
    _prefix(prefix)
    if deliver is not None and not callable(deliver):raise TypeError("Invalid team invitation delivery adapter")
    if not callable(getattr(auth,"current_user",None)):raise TypeError("Authenticated user resolver required")
    if getattr(app.state,"mss_jetstream_installed",False):
        previous=app.state.mss_jetstream_configuration
        if previous[:3]!=(auth,prefix,retention) or (deliver is not None and previous[3] is not deliver):
            raise ValueError("Jetstream already installed with different configuration")
        return False
    service=Teams(auth.db)
    routers=(team_router(auth,deliver),active_team_router(auth),roster_router(service,auth.current_user))
    if retention:routers+=(retention_router(service,auth),)
    for router in routers:app.include_router(router,prefix=prefix)
    app.state.mss_jetstream_configuration=(auth,prefix,retention,deliver)
    app.state.mss_jetstream_retention=retention
    app.state.mss_jetstream_installed=True
    return True

def install_configured_teams(app,auth,settings):
    if not isinstance(settings,JetstreamSettings):raise TypeError("Expected Jetstream settings")
    if not (settings.enabled or settings.legacy_enabled):return False
    if getattr(app.state,"mss_jetstream_installed",False):
        return install_jetstream(app,auth,prefix=settings.prefix,retention=settings.retention)
    return install_jetstream(app,auth,deliver=smtp_delivery_from_env(purpose="team-invitation"),
                            prefix=settings.prefix,retention=settings.retention)

def install_jetstream_from_env(app,auth,*,environ=None):
    settings=JetstreamSettings.from_env(environ)
    if not settings.enabled:return False
    return install_configured_teams(app,auth,settings)
