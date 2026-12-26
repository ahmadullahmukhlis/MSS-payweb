"""Optional generated starter public flash API with shared application service."""
from dataclasses import dataclass
import os
from .session_flash import SessionFlash
from .session_flash_api import install_public_flash
from .session_flash_review_api import ReviewedFlash,reviewed_flash_router

@dataclass(frozen=True)
class FlashSettings:
    public_keys:tuple
    max_entries:int=256
    max_bytes:int=1048576
    reviewed:bool=False
    def __post_init__(self):
        if type(self.reviewed) is not bool:raise ValueError('Invalid reviewed flash flag')
        if type(self.public_keys) is not tuple:raise ValueError("Expected flash key tuple")
        keys=SessionFlash(None)._selection(self.public_keys)
        if any(key in ("__proto__","prototype","constructor") for key in keys):raise ValueError("Unsafe public flash key")
        SessionFlash(None,max_entries=self.max_entries,max_bytes=self.max_bytes)
    @classmethod
    def from_env(cls,environ=None):
        env=os.environ if environ is None else environ
        value=env.get("PYWEB_PUBLIC_FLASH","false")
        if not isinstance(value,str) or value.lower() not in ("true","false"):raise ValueError("Invalid public flash flag")
        if value.lower()=="false":return None
        names=env.get("PYWEB_PUBLIC_FLASH_KEYS","")
        if not isinstance(names,str) or len(names)>2600:raise ValueError("Invalid public flash keys")
        def integer(name,default):
            raw=env.get(name,str(default))
            if not isinstance(raw,str) or not raw.isascii() or not raw.isdecimal() or len(raw)>8:raise ValueError("Invalid flash quota")
            return int(raw)
        reviewed=env.get("PYWEB_PUBLIC_FLASH_REVIEWED","false")
        if not isinstance(reviewed,str) or reviewed.lower() not in ("true","false"):raise ValueError("Invalid reviewed flash flag")
        return cls(tuple(names.split(",")),integer("PYWEB_FLASH_MAX_ENTRIES",256),integer("PYWEB_FLASH_MAX_BYTES",1048576),reviewed.lower()=="true")

def install_configured_flash(app,auth,settings,*,prefix="/api"):
    if not isinstance(settings,FlashSettings):raise TypeError("Expected flash settings")
    config=(auth,settings,prefix)
    previous=getattr(app.state,"mss_flash_settings",None)
    if previous is not None:
        if previous!=config:raise ValueError("Flash configuration changed")
        return app.state.mss_flash_service
    service=ReviewedFlash(auth.sessions,max_entries=settings.max_entries,max_bytes=settings.max_bytes)
    install_public_flash(app,auth,public_keys=settings.public_keys,prefix=prefix,service=service)
    if settings.reviewed:
        app.include_router(reviewed_flash_router(service,public_keys=settings.public_keys),prefix=prefix)
    app.state.mss_flash_settings=config
    app.state.mss_flash_service=service
    return service

def install_flash_from_env(app,auth,*,environ=None,prefix="/api"):
    settings=FlashSettings.from_env(environ)
    return None if settings is None else install_configured_flash(app,auth,settings,prefix=prefix)
