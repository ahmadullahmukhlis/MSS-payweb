from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.auth import Auth
from pyweb.database import Database, Model
from pyweb.password_recovery import password_recovery_router


def test_password_reset_lifecycle(tmp_path):
    db = Database("sqlite:///" + str(tmp_path / "recovery.sqlite"))
    auth = Auth(db)
    Model.metadata.create_all(db.engine)
    deliveries = []
    app = FastAPI()
    app.include_router(auth.router, prefix="/api")
    app.include_router(password_recovery_router(auth, lambda email, token: deliveries.append((email, token))), prefix="/api")
    original = {"email": "recovery@example.test", "password": "original-password-123"}
    try:
        with TestClient(app) as client:
            registered = client.post("/api/auth/register", json=original)
            assert registered.status_code == 201
            headers = {"Authorization": "Bearer " + registered.json()["access_token"]}
            assert client.get("/api/auth/me", headers=headers).status_code == 200
            base = "/api/auth/password"
            assert client.get(base + "/status").json() == {"enabled": True}
            known = client.post(base + "/forgot", json={"email": original["email"]})
            unknown = client.post(base + "/forgot", json={"email": "unknown@example.test"})
            assert known.status_code == unknown.status_code == 202
            assert known.json() == unknown.json()
            assert len(deliveries) == 1
            email, token = deliveries[0]
            assert email == original["email"]
            assert token not in known.text
            new = {"token": token, "password": "replacement-password-456"}
            assert client.post(base + "/reset", json=new).status_code == 200
            assert client.post(base + "/reset", json=new).status_code == 422
            assert client.get("/api/auth/me", headers=headers).status_code == 401
            assert client.post("/api/auth/login", json=original).status_code == 401
            assert client.post("/api/auth/login", json={"email": email, "password": new["password"]}).status_code == 200
    finally:
        db.dispose()
