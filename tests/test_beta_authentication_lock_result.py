from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.auth import Auth,User,Token,AccountState
from pyweb.database import Database


def test_bearer_login_and_revocation_with_real_database():
    db=Database("sqlite://")
    try:
        User.__table__.create(db.engine)
        Token.__table__.create(db.engine)
        AccountState.__table__.create(db.engine)
        auth=Auth(db,secure_cookies=False)
        app=FastAPI()
        app.include_router(auth.router,prefix="/api")
        credentials={"email":"beta@example.test","password":"Beta-test-passphrase-2027!"}
        with TestClient(app) as client:
            response=client.post("/api/register",json=credentials)
            assert response.status_code==201
            response=client.post("/api/login",json=credentials)
            assert response.status_code==200
            headers={"Authorization":"Bearer "+response.json()["access_token"]}
            assert client.get("/api/me",headers=headers).status_code==200
            assert client.post("/api/logout",headers=headers).status_code==204
            assert client.get("/api/me",headers=headers).status_code==401
    finally:db.dispose()
