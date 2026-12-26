"""Opt-in team backend installation for generated and existing applications."""
import os
from .team_routes import team_router
from .password_recovery import smtp_delivery_from_env

def install_teams(app,auth,*,deliver=None,prefix="/api"):
    if getattr(app.state,"mss_teams_installed",False):return False
    if deliver is not None and not callable(deliver):raise TypeError("Invalid invitation delivery adapter")
    app.include_router(team_router(auth,deliver),prefix=prefix)
    app.state.mss_teams_installed=True
    return True

def install_teams_from_env(app,auth):
    enabled=os.getenv("PYWEB_TEAMS","false").lower()
    if enabled not in ("true","false"):raise ValueError("Invalid PYWEB_TEAMS setting")
    if enabled=="false":return False
    return install_teams(app,auth,deliver=smtp_delivery_from_env(purpose="team-invitation"))
