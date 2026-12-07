import pytest
from fastapi import FastAPI,Depends,HTTPException
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import Auth,User,Token
from pyweb.security import BrowserSession
from pyweb.auth_guards import AuthManager,CallbackGuard,Principal

def test_guards_integration():
    db=Database("sqlite://")
    for model in (User,Token,BrowserSession):model.__table__.create(db.engine)
    auth=Auth(db,secure_cookies=False)
    app=FastAPI()
    app.include_router(auth.router)
    @app.get("/private")
    def private(user=Depends(auth.guards.require("api","web"))):return user
    @app.post("/web")
    def web(user=Depends(auth.guards.require("web"))):return user
    @app.get("/optional")
    def optional(user=Depends(auth.guards.optional("api"))):return user
    @app.get("/guest")
    def guest(user=Depends(auth.guards.guest("api"))):return {"ok":True}
    client=TestClient(app)
    assert client.get("/private").status_code==401
    assert client.get("/optional").json() is None
    credentials={"email":"test@example.org","password":"example-password-123"}
    token=client.post("/auth/register",json=credentials).json()["access_token"]
    headers={"Authorization":"Bearer "+token}
    assert client.get("/private",headers=headers).json()["email"]==credentials["email"]
    assert client.get("/guest",headers=headers).status_code==403
    # AccountState is required for login MFA checks.
    from pyweb.accounts import AccountState
    AccountState.__table__.create(db.engine)
    csrf=client.post("/auth/session/login",json=credentials).json()["csrf_token"]
    assert client.get("/private").status_code==200
    assert client.get("/private",headers={"Authorization":"Bearer invalid"}).status_code==401
    assert client.post("/web").status_code==403
    assert client.post("/web",headers={"X-CSRF-Token":csrf}).status_code==200
    db.engine.dispose()

def test_custom_guard():
    manager=AuthManager().register("api",CallbackGuard(lambda request:Principal(7,{"role":"staff"})))
    assert manager.resolve(None).public()=={"id":7,"role":"staff"}
    with pytest.raises(ValueError):manager.register("api",CallbackGuard(lambda r:None))
