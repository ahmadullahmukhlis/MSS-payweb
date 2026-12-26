"""Opt-in personal token installation; applications own every ability decision."""
import os
import re
from importlib import import_module
from .personal_tokens import PersonalTokens
from .personal_token_routes import personal_token_router

def install_personal_tokens(app,auth,*,abilities,authorize,prefix="/api"):
    existing=getattr(app.state,"mss_personal_tokens",None)
    if existing is not None:
        if getattr(existing,"_installed_auth",None) is not auth:
            raise RuntimeError("Personal tokens already installed for a different authentication service")
        return existing
    if not callable(getattr(auth,"recent_user",None)):
        raise RuntimeError("Install Fortify recent authentication before personal tokens")
    if not callable(getattr(auth,"current_user",None)):
        raise TypeError("Authentication dependency required")
    if not isinstance(prefix,str) or not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",prefix):
        raise ValueError("Invalid API prefix")
    if not isinstance(abilities,(list,tuple,set,frozenset)) or not 1<=len(abilities)<=100:
        raise ValueError("Explicit ability catalog required")
    if not callable(authorize):
        raise TypeError("Explicit authorization callback required")
    service=PersonalTokens(auth.db,abilities,authorize)
    app.include_router(personal_token_router(service,auth.current_user,auth.recent_user),prefix=prefix)
    service._installed_auth=auth
    app.state.mss_personal_tokens=service
    return service

def install_personal_tokens_from_env(app,auth):
    value=os.getenv("PYWEB_PERSONAL_TOKENS","false").lower()
    if value not in ("true","false"):
        raise ValueError("PYWEB_PERSONAL_TOKENS must be true or false")
    if value=="false":
        return None
    if getattr(app.state,"mss_personal_tokens",None) is not None:
        return app.state.mss_personal_tokens
    abilities=[part.strip() for part in os.getenv("PYWEB_PERSONAL_TOKEN_ABILITIES","").split(",")]
    if not all(abilities) or len(abilities)!=len(set(abilities)):
        raise ValueError("Configure distinct personal token abilities")
    policy=os.getenv("PYWEB_PERSONAL_TOKEN_POLICY","")
    if not re.fullmatch(r"app(?:\.[A-Za-z_][A-Za-z0-9_]*)+:[A-Za-z_][A-Za-z0-9_]*",policy):
        raise ValueError("Configure application policy as app.module:function")
    module,name=policy.split(":")
    authorize=getattr(import_module(module),name)
    return install_personal_tokens(app,auth,abilities=abilities,authorize=authorize)
