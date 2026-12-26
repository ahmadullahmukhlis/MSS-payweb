"""Explicit opt-in notification content installation for starter applications."""
from dataclasses import dataclass
import os,re
from .notification_inbox_install import PATH,resolve_callback
from .notification_content_api import notification_content_router

@dataclass(frozen=True)
class ContentSettings:
    recipient:str
    policy:str
    def __post_init__(self):
        for value in (self.recipient,self.policy):
            if not isinstance(value,str) or len(value)>240 or not re.fullmatch(PATH,value):
                raise ValueError("Configure content recipient and policy callbacks")
    @classmethod
    def from_env(cls,environ=None,*,enabled=None):
        env=os.environ if environ is None else environ
        if enabled is None:
            flag=env.get("PYWEB_NOTIFICATION_CONTENT","false")
            if not isinstance(flag,str) or flag.lower() not in ("true","false"):raise ValueError("Invalid content flag")
            enabled=flag.lower()=="true"
        if type(enabled) is not bool:raise ValueError("Invalid content flag")
        if not enabled:return None
        return cls(env.get("PYWEB_NOTIFICATION_CONTENT_RECIPIENT",""),env.get("PYWEB_NOTIFICATION_CONTENT_POLICY",""))
    def resolve(self):
        return resolve_callback(self.recipient),resolve_callback(self.policy)

def install_notification_content(app,auth,*,recipient_for,authorize,prefix="/api"):
    if not isinstance(prefix,str) or (prefix and not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",prefix)):
        raise ValueError("Invalid content prefix")
    configuration=(auth,recipient_for,authorize,prefix)
    previous=getattr(app.state,"mss_notification_content",None)
    if previous is not None:
        if previous!=configuration:raise ValueError("Notification content configuration changed")
        return False
    router=notification_content_router(auth,recipient_for=recipient_for,authorize=authorize)
    app.include_router(router,prefix=prefix)
    app.state.mss_notification_content=configuration
    return True

def install_configured_content(app,auth,settings,*,prefix="/api"):
    if not isinstance(settings,ContentSettings):raise TypeError("Expected content settings")
    recipient,policy=settings.resolve()
    return install_notification_content(app,auth,recipient_for=recipient,authorize=policy,prefix=prefix)

def install_content_from_env(app,auth,*,environ=None,prefix="/api"):
    settings=ContentSettings.from_env(environ)
    return False if settings is None else install_configured_content(app,auth,settings,prefix=prefix)
