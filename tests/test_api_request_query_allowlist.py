from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.api_request_query_allowlist import query_policy

def test_query():
    app=FastAPI()
    @app.get("/")
    def index(q=Depends(query_policy(allowed=["page","tag"],repeatable=["tag"]))):return {"ok":True}
    client=TestClient(app)
    assert client.get("/?tag=a&tag=b").status_code==200
    assert client.get("/?page=1&page=2").status_code==400
    assert client.get("/?unknown=1").status_code==400
