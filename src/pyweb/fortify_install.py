"""Mount the existing headless account API independently of frontend technology."""
from .fortify import fortify_router
from .password_recovery import smtp_delivery_from_env
from .services import RateLimiter

def install_fortify(app, auth, *, deliver=None, prefix="/api", limiter=None, account_limiter=None, recent_key=None, confirmation_ttl=300):
    if getattr(app.state, "mss_fortify_installed", False):
        return False
    if deliver is not None and not callable(deliver):
        raise TypeError("Invalid Fortify delivery adapter")
    from .recent_auth import RecentAuthentication
    recent=RecentAuthentication(auth,key=recent_key,ttl=confirmation_ttl)
    app.include_router(fortify_router(auth, deliver, recent=recent,
        limiter=limiter if limiter is not None else RateLimiter(10,60),
        account_limiter=account_limiter if account_limiter is not None else RateLimiter(5,60)), prefix=prefix)
    app.state.mss_fortify_installed=True
    return True

def delivery_from_env():
    return smtp_delivery_from_env(purpose="account")
