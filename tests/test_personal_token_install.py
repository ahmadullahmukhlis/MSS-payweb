from types import SimpleNamespace
from fastapi import FastAPI
import pytest
from pyweb.personal_token_install import install_personal_tokens, install_personal_tokens_from_env

def resolver():
    return {"id":1,"email":"test@example.org"}

def authorize(user,action,abilities):
    return action in {"list","issue","revoke","use"} and abilities <= {"records:read"}

def test_disabled_and_explicit_policy(monkeypatch):
    app=FastAPI()
    auth=SimpleNamespace(db=object(),current_user=resolver,recent_user=resolver)
    monkeypatch.setenv("PYWEB_PERSONAL_TOKENS","false")
    assert install_personal_tokens_from_env(app,auth) is None
    monkeypatch.setenv("PYWEB_PERSONAL_TOKENS","true")
    monkeypatch.delenv("PYWEB_PERSONAL_TOKEN_ABILITIES",raising=False)
    with pytest.raises(ValueError):install_personal_tokens_from_env(app,auth)
    with pytest.raises(TypeError):install_personal_tokens(app,auth,abilities=["records:read"],authorize=None)
    with pytest.raises(ValueError):install_personal_tokens(app,auth,abilities=[],authorize=authorize)

def test_mount_once_and_requires_recent_auth():
    app=FastAPI()
    auth=SimpleNamespace(db=object(),current_user=resolver)
    with pytest.raises(RuntimeError):install_personal_tokens(app,auth,abilities=["records:read"],authorize=authorize)
    auth.recent_user=resolver
    service=install_personal_tokens(app,auth,abilities=["records:read"],authorize=authorize)
    count=len(app.routes)
    assert install_personal_tokens(app,auth,abilities=["records:read"],authorize=authorize) is service
    assert len(app.routes)==count
    assert any(route.path=="/api/account/personal-tokens/abilities" for route in app.routes)
    with pytest.raises(ValueError):service.require("records:write")
