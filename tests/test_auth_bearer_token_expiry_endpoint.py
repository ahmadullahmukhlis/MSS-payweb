from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import Auth,User,Token
from pyweb.auth_bearer_token_expiry_endpoint import lifetime_router
def test_lifetime():
    db=Database("sqlite://")
    for model in (User,Token):model.__table__.create(db.engine)
    auth=Auth(db)
    app=FastAPI()
    app.include_router(auth.router)
    app.include_router(lifetime_router(auth))
    c=TestClient(app)
    assert c.get("/auth/token/lifetime").status_code==401
    token=c.post("/auth/register",json={"email":"life@example.org","password":"example long password"}).json()["access_token"]
    response=c.get("/auth/token/lifetime",headers={"Authorization":"Bearer "+token})
    assert response.status_code==200 and 0<response.json()["expires_in"]<=86400
    assert response.headers["cache-control"]=="no-store"
