from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.security_request_query_budget import QueryBudget
def test_budget():
    app=FastAPI()
    app.add_middleware(QueryBudget,max_bytes=20,max_fields=2)
    @app.get("/")
    def index():return {}
    c=TestClient(app)
    assert c.get("/?a=1&b=2").status_code==200
    assert c.get("/?a=1&b=2&c=3").status_code==400
    assert c.get("/?a="+"x"*30).status_code==414
