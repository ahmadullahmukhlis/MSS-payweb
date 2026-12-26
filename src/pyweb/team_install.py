"""Compatibility installer for the original team feature flag."""
from .jetstream_install import JetstreamSettings,install_jetstream,install_configured_teams

def install_teams(app,auth,*,deliver=None,prefix="/api",retention=False):
    result=install_jetstream(app,auth,deliver=deliver,prefix=prefix,retention=retention)
    app.state.mss_teams_installed=True
    return result

def install_teams_from_env(app,auth,*,environ=None):
    settings=JetstreamSettings.from_env(environ)
    if not settings.legacy_enabled:return False
    result=install_configured_teams(app,auth,settings)
    app.state.mss_teams_installed=True
    return result
