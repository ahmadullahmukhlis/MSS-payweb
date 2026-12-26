"""Mount the existing headless account API independently of frontend technology."""
import base64
import binascii
import hashlib
import hmac
import os
import re
from .fortify import fortify_router
from .password_recovery import smtp_delivery_from_env
from .services import RateLimiter

def _decode_secret(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}=",value):
        raise ValueError("Signing secret must be a URL-safe base64 encoded 32-byte key")
    try: decoded=base64.b64decode(value,altchars=b"-_",validate=True)
    except (ValueError,binascii.Error):raise ValueError("Invalid signing secret") from None
    if len(decoded)!=32 or base64.urlsafe_b64encode(decoded).decode()!=value:
        raise ValueError("Invalid signing secret")
    return decoded

def recent_auth_key_from_env(environ=None,*,required=False):
    """Derive a dedicated proof key without reusing the encryption key directly."""
    if type(required) is not bool:raise ValueError("Invalid required policy")
    env=os.environ if environ is None else environ
    dedicated=env.get("PYWEB_RECENT_AUTH_KEY")
    application=env.get("APP_KEY")
    if dedicated is None and application is None:
        if required:raise ValueError("A persistent recent authentication signing key is required")
        return None
    source=dedicated if dedicated is not None else application
    return hmac.new(_decode_secret(source),b"pyweb:fortify:recent-auth:v1",hashlib.sha256).digest()

def install_fortify(app, auth, *, deliver=None, prefix="/api", limiter=None, account_limiter=None, recent_key=None, confirmation_ttl=300):
    if getattr(app.state, "mss_fortify_installed", False):
        return False
    if deliver is not None and not callable(deliver):
        raise TypeError("Invalid Fortify delivery adapter")
    from .recent_auth import RecentAuthentication
    if recent_key is None:
        recent_key=recent_auth_key_from_env(required=os.getenv("APP_ENV","local").lower()=="production")
    recent=RecentAuthentication(auth,key=recent_key,ttl=confirmation_ttl)
    app.include_router(fortify_router(auth, deliver, recent=recent,
        limiter=limiter if limiter is not None else RateLimiter(10,60),
        account_limiter=account_limiter if account_limiter is not None else RateLimiter(5,60)), prefix=prefix)
    app.state.mss_fortify_installed=True
    return True

def delivery_from_env():
    return smtp_delivery_from_env(purpose="account")
