import ast
from pathlib import Path
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import Auth,User,Token
from pyweb.accounts import AccountState,AccountAction
from pyweb.security import BrowserSession
from pyweb.recovery import RecoveryCode
from pyweb.personal_tokens import PersonalToken
from pyweb.fortify import DeleteAccount
from pyweb.fortify_install import install_fortify
import pyweb.fortify as fortify

def test_module_has_single_router_and_models():
    module=ast.parse(Path(fortify.__file__).read_text())
    names=[node.name for node in module.body if isinstance(node,(ast.FunctionDef,ast.ClassDef))]
    assert len(names)==len(set(names))
    assert "ProfileEmail" in names and "DeleteAccount" in names
    assert "fortify_router" in names and "verified_dependency" in names

@pytest.mark.parametrize("value",["delete","DELETE ","DELETE\n","DELET","DELETEDELETE"])
def test_confirmation_exact(value):
    from pydantic import ValidationError
    with pytest.raises(ValidationError):DeleteAccount(password="long-password-123",confirmation=value)

def test_route_registration_and_credential_cleanup(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"account.db"))
    for model in (User,Token,AccountState,AccountAction,BrowserSession,RecoveryCode,PersonalToken):
        model.__table__.create(db.engine)
    auth=Auth(db,secure_cookies=False,spa_sessions=True)
    app=FastAPI();app.include_router(auth.router)
    install_fortify(app,auth,recent_key=b"k"*32)
    from pyweb.core_router_versioned_group import _http_route_inventory
    paths=[(row["path"],method) for row in _http_route_inventory(app) for method in row["methods"]]
    for path in ("/api/account/profile/delete","/api/account/profile/email","/api/account/password/change","/api/account/password/confirm"):
        assert paths.count((path,"POST"))==1
    try:
        with TestClient(app) as client:
            payload={"email":"owner@example.test","password":"long-password-123"}
            token=client.post("/auth/register",json=payload).json()["access_token"]
            headers={"Authorization":"Bearer "+token}
            uid=client.get("/auth/me",headers=headers).json()["id"]
            from pyweb.personal_tokens import PersonalTokens
            personal=PersonalTokens(db,["read"],lambda *a:True)
            personal.issue({"id":uid},"CLI",["read"])
            assert client.post("/api/account/profile/delete",headers=headers,json={"password":payload["password"],"confirmation":"delete"}).status_code==422
            assert client.get("/auth/me",headers=headers).status_code==200
            response=client.post("/api/account/profile/delete",headers=headers,json={"password":payload["password"],"confirmation":"DELETE"})
            assert response.status_code==200 and response.json()["deleted"]
            assert "httponly" in response.headers["set-cookie"].lower()
            assert client.get("/auth/me",headers=headers).status_code==401
            with db.transaction() as session:
                from sqlalchemy import select,func
                assert session.scalar(select(func.count()).select_from(PersonalToken))==0
                assert session.get(User,uid) is None
    finally:db.dispose()
