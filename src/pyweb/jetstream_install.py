"""Opt-in Jetstream team, active-team and roster API installation."""
import os
import re
from .teams import Teams
from .team_routes import team_router
from .jetstream import active_team_router
from .jetstream_roster_api import roster_router
from .password_recovery import smtp_delivery_from_env

def install_jetstream(app, auth, *, deliver=None, prefix="/api"):
    if getattr(app.state, "mss_jetstream_installed", False):
        return False
    if deliver is not None and not callable(deliver):
        raise TypeError("Invalid team invitation delivery adapter")
    if not isinstance(prefix, str) or (prefix and not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*", prefix)):
        raise ValueError("Invalid Jetstream API prefix")
    if not callable(getattr(auth, "current_user", None)):
        raise TypeError("Authenticated user resolver required")
    service = Teams(auth.db)
    routers = (team_router(auth, deliver), active_team_router(auth), roster_router(service, auth.current_user))
    for router in routers:
        app.include_router(router, prefix=prefix)
    app.state.mss_jetstream_installed = True
    return True

def install_jetstream_from_env(app, auth):
    value = os.getenv("PYWEB_JETSTREAM_TEAMS", "false").lower()
    if value not in ("true", "false"):
        raise ValueError("PYWEB_JETSTREAM_TEAMS must be true or false")
    if value == "false":
        return False
    if getattr(app.state, "mss_jetstream_installed", False):
        return False
    return install_jetstream(app, auth, deliver=smtp_delivery_from_env(purpose="team-invitation"))
