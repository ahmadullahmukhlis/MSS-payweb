from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.security_fetch_metadata_guard import fetch_metadata_guard
def test_guard():
    app=FastAPI()
    @app.post("/",dependencies=[Depends(fetch_metadata_guard)])
    def save():return {}
    c=TestClient(app)
    assert c.post("/",headers={"Sec-Fetch-Site":"cross-site"}).status_code==403
    assert c.post("/",headers={"Sec-Fetch-Site":"same-origin"}).status_code==200
    assert c.post("/").status_code==200
