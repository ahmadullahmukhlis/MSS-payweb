from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.security_cookie_duplicate_guard import cookie_guard
def test_guard():
    app=FastAPI()
    @app.get("/",dependencies=[Depends(cookie_guard("session"))])
    def index():return {}
    c=TestClient(app)
    assert c.get("/",headers={"Cookie":"session=a; session=b"}).status_code==400
    assert c.get("/",headers={"Cookie":"session=a; other=b"}).status_code==200
