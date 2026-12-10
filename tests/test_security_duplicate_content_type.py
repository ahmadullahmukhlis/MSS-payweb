from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.security_duplicate_content_type import UniqueContentType
def test_content_type():
    app=FastAPI()
    app.add_middleware(UniqueContentType)
    @app.post("/")
    def save():return {}
    c=TestClient(app)
    assert c.post("/",headers=[("Content-Type","application/json"),("Content-Type","text/plain")]).status_code==400
    assert c.post("/",json={}).status_code==200
