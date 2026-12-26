"""Opt-in starter inbox configuration; application policy is always required."""
from dataclasses import dataclass
from importlib import import_module
from inspect import iscoroutinefunction
import os
import re
from .notification_inbox_api import install_notification_inbox

PATH=r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*:[A-Za-z_][A-Za-z0-9_]*"

def resolve_callback(path):
    if not isinstance(path,str) or len(path)>240 or not re.fullmatch(PATH,path):
        raise ValueError("Expected module:function callback")
    module,name=path.split(":")
    callback=getattr(import_module(module),name,None)
    if not callable(callback) or iscoroutinefunction(callback) or iscoroutinefunction(getattr(callback,"__call__",None)):
        raise ValueError("Expected synchronous inbox callback")
    return callback

@dataclass(frozen=True)
class InboxSettings:
    recipient:str
    policy:str
    def __post_init__(self):
        for value in (self.recipient,self.policy):
            if not isinstance(value,str) or len(value)>240 or not re.fullmatch(PATH,value):
                raise ValueError("Configure both inbox callbacks")
    @classmethod
    def from_env(cls,environ=None,*,enabled=None):
        env=os.environ if environ is None else environ
        if enabled is None:
            value=env.get("PYWEB_NOTIFICATION_INBOX","false")
            if not isinstance(value,str) or value.lower() not in ("true","false"):raise ValueError("Invalid inbox setting")
            enabled=value.lower()=="true"
        if type(enabled) is not bool:raise ValueError("Invalid inbox setting")
        if not enabled:return None
        return cls(env.get("PYWEB_NOTIFICATION_INBOX_RECIPIENT",""),env.get("PYWEB_NOTIFICATION_INBOX_POLICY",""))
    def resolve(self):
        return resolve_callback(self.recipient),resolve_callback(self.policy)

def install_configured_inbox(app,auth,settings,*,prefix="/api"):
    if not isinstance(settings,InboxSettings):raise TypeError("Expected inbox settings")
    recipient,policy=settings.resolve()
    return install_notification_inbox(app,auth,recipient_for=recipient,authorize=policy,prefix=prefix)

def install_inbox_from_env(app,auth,*,environ=None,prefix="/api"):
    settings=InboxSettings.from_env(environ)
    if settings is None:return False
    return install_configured_inbox(app,auth,settings,prefix=prefix)
