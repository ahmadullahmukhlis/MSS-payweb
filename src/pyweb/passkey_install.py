"""Explicit passkey configuration for generated and existing applications."""
from dataclasses import dataclass
import os
import re
from .passkeys import Passkeys
from .passkey_routes import passkey_router
from .passkey_management import install_passkey_management

@dataclass(frozen=True)
class PasskeySettings:
    rp_id:str
    origin:str
    name:str="PyWeb"
    management:bool=False
    def __post_init__(self):
        if not isinstance(self.rp_id,str) or not re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?",self.rp_id) or ".." in self.rp_id:
            raise ValueError("Invalid passkey RP ID")
        if not isinstance(self.origin,str) or not self.origin:raise ValueError("Invalid passkey origin")
        if not isinstance(self.name,str) or not 1<=len(self.name)<=120 or not self.name.strip() or any(ord(c)<32 for c in self.name):
            raise ValueError("Invalid passkey RP name")
        if type(self.management) is not bool:raise ValueError("Invalid passkey management setting")
    @classmethod
    def from_env(cls,environ=None):
        env=os.environ if environ is None else environ
        rp=env.get("PYWEB_PASSKEY_RP_ID","")
        origin=env.get("PYWEB_PASSKEY_ORIGIN","")
        management=env.get("PYWEB_PASSKEY_MANAGEMENT","false").lower()
        if management not in ("true","false"):raise ValueError("Invalid PYWEB_PASSKEY_MANAGEMENT")
        if not rp and not origin and management=="false":return None
        if not rp or not origin:raise ValueError("Configure passkey RP ID and origin together")
        return cls(rp,origin,env.get("PYWEB_PASSKEY_RP_NAME","PyWeb"),management=="true")

def install_passkeys(app,auth,settings,*,prefix="/api",backend=None):
    if not isinstance(settings,PasskeySettings):raise TypeError("Expected passkey settings")
    if not isinstance(prefix,str) or (prefix and not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",prefix)):
        raise ValueError("Invalid passkey prefix")
    if not callable(getattr(auth,"current_user",None)):raise TypeError("Authentication required")
    if settings.management and not callable(getattr(auth,"recent_user",None)):
        raise ValueError("Install Fortify before passkey management")
    previous=getattr(app.state,"mss_passkeys",None)
    if previous is not None:
        if app.state.mss_passkey_configuration!=(auth,settings,prefix):raise ValueError("Passkeys already installed with different configuration")
        return previous
    service=Passkeys(auth.db,settings.rp_id,settings.origin,rp_name=settings.name,backend=backend)
    router=passkey_router(auth,service)
    if settings.management:install_passkey_management(app,auth,service,prefix=prefix)
    app.include_router(router,prefix=prefix)
    app.state.mss_passkeys=service
    app.state.mss_passkey_configuration=(auth,settings,prefix)
    return service

def install_passkeys_from_env(app,auth,*,environ=None,backend=None):
    settings=PasskeySettings.from_env(environ)
    if settings is None:return None
    return install_passkeys(app,auth,settings,backend=backend)
