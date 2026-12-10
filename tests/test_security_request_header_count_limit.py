from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.security_request_header_count_limit import HeaderBudget
def test_budget():
    app=FastAPI()
    app.add_middleware(HeaderBudget,max_bytes=1024)
    @app.get("/")
    def index():return {}
    c=TestClient(app)
    assert c.get("/").status_code==200
    assert c.get("/",headers={"X-Test":"x"*1024}).status_code==431
