from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.http_structured_request_headers import required_header

def test_header():
    app=FastAPI()
    @app.get("/")
    def endpoint(value=Depends(required_header("X-Request-Key",validate=str.isalnum))):return {"value":value}
    c=TestClient(app)
    assert c.get("/").status_code==400
    assert c.get("/",headers={"X-Request-Key":"abc"}).json()=={"value":"abc"}
    assert c.get("/",headers=[("X-Request-Key","a"),("X-Request-Key","b")]).status_code==400
