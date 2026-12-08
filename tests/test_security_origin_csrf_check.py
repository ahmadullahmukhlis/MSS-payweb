from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.security_origin_csrf_check import origin_guard
def test_origin():
    app=FastAPI()
    @app.post("/",dependencies=[Depends(origin_guard(["https://example.org"]))])
    def save():return {}
    c=TestClient(app)
    assert c.post("/").status_code==403
    assert c.post("/",headers={"Origin":"https://evil.test"}).status_code==403
    assert c.post("/",headers={"Origin":"https://example.org"}).status_code==200
