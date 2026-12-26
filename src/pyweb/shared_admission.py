"""Shared admission configuration for generated and existing applications."""
from dataclasses import dataclass
import os
import re
from .distributed import SharedRateLimiter
from .fortify_install import install_fortify

@dataclass(frozen=True)
class AdmissionSettings:
    enabled:bool=False
    auth_ip:int=10
    auth_account:int=10
    fortify_ip:int=10
    fortify_account:int=5
    seconds:int=60
    namespace:str="pyweb"
    def __post_init__(self):
        if type(self.enabled) is not bool:raise ValueError("Invalid shared admission flag")
        for value in (self.auth_ip,self.auth_account,self.fortify_ip,self.fortify_account):
            if type(value) is not int or not 1<=value<=100000:raise ValueError("Invalid admission limit")
        if type(self.seconds) is not int or not 1<=self.seconds<=86400:raise ValueError("Invalid admission interval")
        if not isinstance(self.namespace,str) or not re.fullmatch(r"[a-zA-Z0-9_.:-]{1,80}",self.namespace):
            raise ValueError("Invalid admission namespace")
    @classmethod
    def from_env(cls,environ=None):
        env=os.environ if environ is None else environ
        enabled=env.get("PYWEB_SHARED_RATE_LIMIT","false").lower()
        if enabled not in ("true","false"):raise ValueError("Invalid PYWEB_SHARED_RATE_LIMIT")
        def integer(name,default):
            raw=env.get(name,str(default))
            if not isinstance(raw,str) or not re.fullmatch(r"[0-9]{1,6}",raw):
                raise ValueError("Invalid "+name)
            return int(raw)
        return cls(enabled=="true",integer("PYWEB_AUTH_IP_LIMIT",10),
            integer("PYWEB_AUTH_ACCOUNT_LIMIT",10),integer("PYWEB_FORTIFY_IP_LIMIT",10),
            integer("PYWEB_FORTIFY_ACCOUNT_LIMIT",5),integer("PYWEB_RATE_LIMIT_SECONDS",60),
            env.get("PYWEB_RATE_LIMIT_NAMESPACE","pyweb"))
    def backends(self,db):
        return {name:SharedRateLimiter(db,limit,self.seconds,namespace=self.namespace+":"+name)
            for name,limit in (("auth-ip",self.auth_ip),("auth-account",self.auth_account),
                ("fortify-ip",self.fortify_ip),("fortify-account",self.fortify_account))}

def install_shared_admission(app,auth,*,settings=None,deliver=None,recent_key=None,prefix="/api"):
    settings=AdmissionSettings.from_env() if settings is None else settings
    if not isinstance(settings,AdmissionSettings):raise TypeError("Expected admission settings")
    if getattr(app.state,"mss_fortify_installed",False):
        raise ValueError("Configure admission before installing Fortify")
    if not settings.enabled:
        return install_fortify(app,auth,deliver=deliver,recent_key=recent_key,prefix=prefix)
    backends=settings.backends(auth.db)
    result=install_fortify(app,auth,deliver=deliver,recent_key=recent_key,prefix=prefix,
        limiter=backends["fortify-ip"],account_limiter=backends["fortify-account"])
    auth.limiter=backends["auth-ip"]
    auth.account_limiter=backends["auth-account"]
    app.state.mss_admission_backends=backends
    return result
