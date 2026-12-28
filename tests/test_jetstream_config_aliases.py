import pytest
from types import SimpleNamespace
from fastapi import FastAPI
from pyweb.jetstream_install import JetstreamSettings,install_jetstream,install_jetstream_from_env
from pyweb.team_install import install_teams_from_env
from pyweb.core_router_versioned_group import _http_route_inventory

def auth():
    return SimpleNamespace(db=object(),current_user=lambda:{"id":1},recent_user=lambda:{"id":1})

def test_environment_flags_and_aliases(monkeypatch):
    monkeypatch.setattr("pyweb.jetstream_install.smtp_delivery_from_env",lambda **kw:None)
    env={"PYWEB_TEAMS":"true","PYWEB_JETSTREAM_INVITE_RETENTION":"true","PYWEB_JETSTREAM_API_PREFIX":"/v2"}
    app=FastAPI();a=auth()
    assert not install_jetstream_from_env(app,a,environ=env)
    assert install_teams_from_env(app,a,environ=env)
    routes=tuple(_http_route_inventory(app))
    paths=[route['path'] for route in routes]
    assert "/v2/account/team-retention/{tid}/expired/prune" in paths
    assert not install_teams_from_env(app,a,environ=env)
    assert not install_jetstream_from_env(app,a,environ={**env,"PYWEB_JETSTREAM_TEAMS":"true"})
    assert routes==tuple(_http_route_inventory(app))
    assert paths.count('/v2/account/team-retention/{tid}/expired/prune')==1
    assert app.state.mss_teams_installed
    with pytest.raises(ValueError):install_teams_from_env(app,a,environ={**env,"PYWEB_JETSTREAM_API_PREFIX":"/v3"})
    with pytest.raises(ValueError):install_teams_from_env(app,a,environ={**env,"PYWEB_JETSTREAM_INVITE_RETENTION":"false"})

@pytest.mark.parametrize("env",[{"PYWEB_TEAMS":"yes"},{"PYWEB_JETSTREAM_TEAMS":True},{"PYWEB_JETSTREAM_INVITE_RETENTION":"true"},{"PYWEB_JETSTREAM_API_PREFIX":"/api/"}])
def test_invalid_settings(env):
    with pytest.raises(ValueError):JetstreamSettings.from_env(env)

def test_installed_authentication_and_delivery_cannot_drift():
    app=FastAPI();a=auth()
    deliver=lambda *args:None
    assert install_jetstream(app,a,deliver=deliver)
    assert not install_jetstream(app,a,deliver=deliver)
    with pytest.raises(ValueError):install_jetstream(app,auth(),deliver=deliver)
    with pytest.raises(ValueError):install_jetstream(app,a,deliver=lambda *args:None)
    with pytest.raises(ValueError):install_jetstream(app,a,retention=True)
