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
    browser_sessions:bool=False
    direct_permissions:bool=False
    notification_inbox:bool=False
    notification_content:bool=False
    notification_preferences:bool=False
    def __post_init__(self):
        if any(type(v) is not bool for v in (self.access,self.security,self.discovery,self.browser_sessions,self.direct_permissions,self.notification_inbox,self.notification_content,self.notification_preferences)):
            raise ValueError("Invalid account service flags")
    @classmethod
    def from_env(cls,environ=None):
        env=os.environ if environ is None else environ
        def flag(name):
            value=env.get(name,"false")
            if not isinstance(value,str) or value.lower() not in ("true","false"):
                raise ValueError("Invalid "+name+" setting")
            return value.lower()=="true"
        return cls(flag("PYWEB_ACCOUNT_ACCESS"),flag("PYWEB_ACCOUNT_SECURITY"),flag("PYWEB_ACCOUNT_DISCOVERY"),flag("PYWEB_BROWSER_SESSION_INVENTORY"),flag("PYWEB_DIRECT_PERMISSIONS"),flag("PYWEB_NOTIFICATION_INBOX"),flag("PYWEB_NOTIFICATION_CONTENT"),flag("PYWEB_NOTIFICATION_PREFERENCES"))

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
        "browser_sessions":bool(getattr(state,"mss_browser_session_inventory",False)),
        "direct_permissions":getattr(state,"mss_direct_permissions",None) is not None,
        "passkeys":getattr(state,"mss_passkeys",None) is not None,
        "passkey_management":bool(getattr(state,"mss_passkey_management_installed",False)),
        "notification_inbox":getattr(state,"mss_notification_inbox",None) is not None,
        "notification_content":getattr(state,"mss_notification_content",None) is not None,
        "notification_preferences":getattr(state,"mss_notification_preferences",None) is not None,
        "invitation_retention":bool(getattr(state,"mss_jetstream_retention",False)),
    }

def install_starter_account_services(app,auth,*,settings=None,prefix="/api"):
    settings=AccountServices.from_env() if settings is None else settings
    if not isinstance(settings,AccountServices):raise TypeError("Expected account service settings")
    if not isinstance(prefix,str) or (prefix and not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",prefix)):
        raise ValueError("Invalid account service prefix")
    if not callable(getattr(auth,"current_user",None)):raise TypeError("Authenticated resolver required")
    if settings.security and not callable(getattr(auth,"recent_user",None)):
        raise ValueError("Install Fortify before account security")
    inbox=None
    if settings.notification_inbox:
        from .notification_inbox_install import InboxSettings
        inbox=InboxSettings.from_env(enabled=True)
        inbox.resolve()
    content=None
    if settings.notification_content:
        from .notification_content_install import ContentSettings
        content=ContentSettings.from_env(enabled=True)
        content.resolve()
    preferences=None
    if settings.notification_preferences:
        from .notification_preferences_install import PreferencesSettings
        preferences=PreferencesSettings.from_env(enabled=True)
        preferences.resolve()
    if settings.browser_sessions:
        from .browser_session_install import install_browser_sessions_from_env
        install_browser_sessions_from_env(app,auth,enabled=True,prefix=prefix)
    if settings.access or settings.direct_permissions:
        install_authorization(app,auth,prefix=prefix,direct=settings.direct_permissions)
    if settings.direct_permissions:
        from .direct_permission_api import install_direct_permissions
        install_direct_permissions(app,auth,prefix=prefix)
    if settings.security:
        install_account_security(app,auth,prefix=prefix)
    if inbox is not None:
        from .notification_inbox_install import install_configured_inbox
        install_configured_inbox(app,auth,inbox,prefix=prefix)
    if content is not None:
        from .notification_content_install import install_configured_content
        install_configured_content(app,auth,content,prefix=prefix)
    if preferences is not None:
        from .notification_preferences_install import install_configured_preferences
        install_configured_preferences(app,auth,preferences,prefix=prefix)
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
