from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.security_duplicate_authorization_header import UniqueAuthorization
def test_unique():
    app=FastAPI()
    app.add_middleware(UniqueAuthorization)
    @app.get("/")
    def index():return {}
    c=TestClient(app)
    assert c.get("/",headers=[("Authorization","Bearer a"),("Authorization","Bearer b")]).status_code==400
    assert c.get("/",headers={"Authorization":"Bearer a"}).status_code==200
