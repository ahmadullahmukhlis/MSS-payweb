"""Opt-in durable notification preferences for generated starters."""
from dataclasses import dataclass
import os,re
from .notification_inbox_install import PATH,resolve_callback
from .notification_preference_policy import NotificationPreferences
from .database_notification_preferences import DatabaseNotificationPreferences
from .notification_preferences_api import notification_preferences_router

def catalog(value):
    if not isinstance(value,tuple) or len(value)>100 or any(not isinstance(v,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,80}",v) for v in value) or len(set(value))!=len(value):
        raise ValueError("Invalid preference catalog")
    return value

@dataclass(frozen=True)
class PreferencesSettings:
    recipient:str
    authorize:str
    policy:str
    channels:tuple
    topics:tuple
    default_channels:tuple=()
    default_muted:tuple=()
    def __post_init__(self):
        for name in (self.recipient,self.authorize,self.policy):
            if not isinstance(name,str) or len(name)>240 or not re.fullmatch(PATH,name):raise ValueError("Explicit preference callbacks required")
        for values in (self.channels,self.topics,self.default_channels,self.default_muted):catalog(values)
        if not self.channels or not set(self.default_channels)<=set(self.channels) or not set(self.default_muted)<=set(self.topics):raise ValueError("Invalid preference defaults")
    @classmethod
    def from_env(cls,environ=None,*,enabled=None):
        env=os.environ if environ is None else environ
        if enabled is None:
            flag=env.get("PYWEB_NOTIFICATION_PREFERENCES","false")
            if not isinstance(flag,str) or flag.lower() not in ("true","false"):raise ValueError("Invalid preference flag")
            enabled=flag.lower()=="true"
        if type(enabled) is not bool:raise ValueError("Invalid preference flag")
        if not enabled:return None
        def values(name):
            raw=env.get(name,"")
            if not isinstance(raw,str) or len(raw)>8100:raise ValueError("Invalid preference catalog")
            return tuple(raw.split(",")) if raw else ()
        return cls(env.get("PYWEB_NOTIFICATION_PREFERENCES_RECIPIENT",""),
                   env.get("PYWEB_NOTIFICATION_PREFERENCES_AUTHORIZE",""),
                   env.get("PYWEB_NOTIFICATION_PREFERENCES_POLICY",""),
                   values("PYWEB_NOTIFICATION_CHANNELS"),values("PYWEB_NOTIFICATION_TOPICS"),
                   values("PYWEB_NOTIFICATION_DEFAULT_CHANNELS"),values("PYWEB_NOTIFICATION_DEFAULT_MUTED"))
    def resolve(self):
        return tuple(resolve_callback(name) for name in (self.recipient,self.authorize,self.policy))

def install_configured_preferences(app,auth,settings,*,prefix="/api"):
    if not isinstance(settings,PreferencesSettings):raise TypeError("Expected preference settings")
    if not isinstance(prefix,str) or (prefix and not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",prefix)):raise ValueError("Invalid preference prefix")
    callbacks=settings.resolve()
    configuration=(auth,settings,prefix,callbacks)
    previous=getattr(app.state,"mss_notification_preferences",None)
    if previous is not None:
        if previous!=configuration:raise ValueError("Notification preference configuration changed")
        return app.state.mss_notification_preference_store
    recipient,authorize,policy=callbacks
    store=DatabaseNotificationPreferences(auth.db,default=NotificationPreferences(settings.default_channels,settings.default_muted))
    router=notification_preferences_router(auth,recipient_for=recipient,load=store.load,save=store.save,authorize=authorize,policy_for=policy,channels=settings.channels,topics=settings.topics)
    app.include_router(router,prefix=prefix)
    app.state.mss_notification_preferences=configuration
    app.state.mss_notification_preference_store=store
    return store

def install_preferences_from_env(app,auth,*,environ=None,prefix="/api"):
    settings=PreferencesSettings.from_env(environ)
    return None if settings is None else install_configured_preferences(app,auth,settings,prefix=prefix)
