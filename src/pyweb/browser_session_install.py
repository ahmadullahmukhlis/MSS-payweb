"""Opt-in browser session management with persistent, domain-separated keys."""
import hashlib
import hmac
import os
import re
from .fortify_install import _decode_secret
from .browser_session_inventory import install_browser_session_inventory

def browser_session_key(environ=None):
    env=os.environ if environ is None else environ
    raw=env.get("PYWEB_BROWSER_SESSION_KEY",env.get("APP_KEY"))
    if raw is None:raise ValueError("Browser session inventory requires a persistent signing key")
    return hmac.new(_decode_secret(raw),b"pyweb:browser-session-inventory:v1",hashlib.sha256).digest()

def _self_policy(user,action):
    identity=user.get("id") if isinstance(user,dict) else None
    return type(identity) is int and 1<=identity<2**63 and action in (
        "list","revoke-selection","revoke-others","prune-expired")

def install_browser_sessions_from_env(app,auth,*,environ=None,enabled=None,prefix="/api",authorize=None):
    env=os.environ if environ is None else environ
    if enabled is None:
        value=env.get("PYWEB_BROWSER_SESSION_INVENTORY","false")
        if not isinstance(value,str) or value.lower() not in ("true","false"):
            raise ValueError("Invalid browser session inventory setting")
        enabled=value.lower()=="true"
    if type(enabled) is not bool:raise ValueError("Invalid browser session inventory flag")
    if not enabled:return False
    if not isinstance(prefix,str) or (prefix and not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",prefix)):
        raise ValueError("Invalid browser session prefix")
    if not callable(getattr(getattr(auth,"recent_auth",None),"status",None)):
        raise ValueError("Install Fortify before browser session inventory")
    if not callable(getattr(getattr(auth,"guards",None),"require",None)):
        raise TypeError("Browser authentication guard required")
    if authorize is not None and not callable(authorize):raise TypeError("Expected session authorization policy")
    raw_ttl=env.get("PYWEB_BROWSER_SESSION_HANDLE_TTL","300")
    if not isinstance(raw_ttl,str) or not re.fullmatch(r"[0-9]{1,3}",raw_ttl) or not 30<=int(raw_ttl)<=600:
        raise ValueError("Invalid browser session handle lifetime")
    key=browser_session_key(env);ttl=int(raw_ttl)
    policy=_self_policy if authorize is None else authorize
    config=(auth,prefix,key,ttl,policy)
    if getattr(app.state,"mss_browser_session_inventory",False):
        if getattr(app.state,"mss_browser_session_config",None)!=config:
            raise ValueError("Browser session inventory already installed with different configuration")
        return False
    installed=install_browser_session_inventory(app,auth,signing_key=key,authorize=policy,prefix=prefix,ttl=ttl)
    app.state.mss_browser_session_config=config
    return installed
