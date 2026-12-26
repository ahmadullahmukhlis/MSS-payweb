from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import Auth, User, Token
from pyweb.accounts import AccountState
from pyweb.security import BrowserSession


def test_cookie_authentication_and_csrf():
    db = Database("sqlite://")
    for model in (User, Token, AccountState, BrowserSession):
        model.__table__.create(db.engine)
    auth = Auth(db, secure_cookies=True, spa_sessions=True)
    app = FastAPI()
    app.include_router(auth.router)

    @app.post("/protected")
    def protected(user=Depends(auth.current_user)):
        return user

    client = TestClient(app, base_url="https://testserver")
    data = {"email": "spa@example.org", "password": "strong-password-123", "remember": True}
    result = client.post("/auth/session/register", json=data)
    assert result.status_code == 201
    assert "HttpOnly" in result.headers["set-cookie"]
    assert "Max-Age=2592000" in result.headers["set-cookie"]
    csrf = result.json()["csrf_token"]
    assert client.get("/auth/session/csrf").json()["csrf_token"] == csrf
    assert client.get("/auth/me").status_code == 200
    assert client.post("/protected").status_code == 403
    assert client.post("/protected", headers={"X-CSRF-Token": csrf}).status_code == 200
    assert client.get("/auth/me", headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert client.post("/auth/session/logout", headers={"X-CSRF-Token": csrf}).status_code == 204
    assert client.get("/auth/me").status_code == 401
    db.engine.dispose()
