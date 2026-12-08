from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import Auth,User
from pyweb.accounts import AccountState
from pyweb.auth_mfa_enrollment_status import status_router
def test_status():
    db=Database("sqlite://")
    for model in (User,AccountState):model.__table__.create(db.engine)
    auth=Auth(db)
    app=FastAPI()
    app.include_router(status_router(auth))
    assert TestClient(app).get("/auth/mfa/status").status_code==401
    app.dependency_overrides[auth.current_user]=lambda:{"id":1}
    response=TestClient(app).get("/auth/mfa/status")
    assert response.json()=={"enabled":False,"recovery_codes_remaining":0}
    assert response.headers["cache-control"]=="no-store"
