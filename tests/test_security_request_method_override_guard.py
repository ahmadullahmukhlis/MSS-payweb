from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.security_request_method_override_guard import RejectMethodOverride
def test_override():
    app=FastAPI()
    app.add_middleware(RejectMethodOverride)
    @app.post("/")
    def save():return {"ok":True}
    c=TestClient(app)
    assert c.post("/").status_code==200
    assert c.post("/",headers={"X-HTTP-Method-Override":"DELETE"}).status_code==400
