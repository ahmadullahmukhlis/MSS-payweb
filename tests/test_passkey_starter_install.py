from types import SimpleNamespace
import pytest
from fastapi import FastAPI
from pyweb.core_router_versioned_group import _http_route_inventory
from pyweb.passkey_install import PasskeySettings,install_passkeys,install_passkeys_from_env

def auth():return SimpleNamespace(db=object(),current_user=lambda:{"id":1},recent_user=lambda:{"id":1})

def test_environment_validation():
    assert PasskeySettings.from_env({}) is None
    for env in ({"PYWEB_PASSKEY_RP_ID":"localhost"},{"PYWEB_PASSKEY_MANAGEMENT":"true"},{"PYWEB_PASSKEY_MANAGEMENT":"yes"},{"PYWEB_PASSKEY_RP_ID":"BAD","PYWEB_PASSKEY_ORIGIN":"https://bad"}):
        with pytest.raises(ValueError):PasskeySettings.from_env(env)

def test_install_and_management():
    app=FastAPI();a=auth();backend=object()
    s=PasskeySettings("localhost","http://localhost",name="MSS",management=True)
    service=install_passkeys(app,a,s,backend=backend,prefix="/v2")
    assert service.rp_name=="MSS"
    paths={r["path"] for r in _http_route_inventory(app)}
    assert "/v2/auth/passkeys/login/start" in paths
    assert "/v2/account/passkeys/status" in paths
    assert install_passkeys(app,a,s,backend=backend,prefix="/v2") is service
    assert len({r["path"] for r in _http_route_inventory(app)})==len(paths)
    with pytest.raises(ValueError):install_passkeys(app,a,s,prefix="/api",backend=backend)

def test_disabled_and_prerequisites():
    app=FastAPI();a=auth()
    assert install_passkeys_from_env(app,a,environ={}) is None
    del a.recent_user
    with pytest.raises(ValueError):install_passkeys(app,a,PasskeySettings("localhost","http://localhost",management=True),backend=object())
    assert not getattr(app.state,"mss_passkeys",None)
    with pytest.raises(ValueError):install_passkeys(app,a,PasskeySettings("example.test","http://example.test"),backend=object())
    service=install_passkeys(app,a,PasskeySettings("localhost","http://localhost"),backend=object())
    assert service and not any(r["path"]=="/api/account/passkeys/status" for r in _http_route_inventory(app))
