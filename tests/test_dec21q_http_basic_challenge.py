import pytest
from fastapi import FastAPI,Depends,HTTPException
from fastapi.testclient import TestClient
from pyweb import http_basic_challenge as b
def test_parse(): assert b.parse_basic("Basic dTpw")==("u","p")
def test_header(): assert b.parse_basic(b.basic_credentials_header("u","p:a"))==("u","p:a")
def test_headers():
    assert b.basic_from_headers([]) is None
    with pytest.raises(ValueError): b.basic_from_headers(["Basic dTpw","Basic dTpw"])
def test_scope(): assert b.basic_from_scope({"headers":[(b"authorization",b"Basic dTpw")]})==("u","p")
def test_match(): assert b.basic_matches("Basic dTpw","u","p") and not b.basic_matches("Basic dTpw","u","x")
def test_verify(): assert b.basic_authorized("Basic dTpw",lambda u,p:(u,p)==("u","p")) and not b.basic_authorized("invalid",lambda u,p:True)
def test_auth():
    assert b.basic_authenticate("Basic dTpw",lambda u,p:True,realm="app")=="u"
    with pytest.raises(HTTPException) as e: b.basic_authenticate("Basic dTpw",lambda u,p:False,realm="app")
    assert e.value.status_code==401
def test_dependency():
    app=FastAPI()
    @app.get("/")
    def route(user=Depends(b.basic_dependency(lambda u,p:p=="p",realm="app"))): return {"user":user}
    client=TestClient(app)
    assert client.get("/").status_code==401
    assert client.get("/",headers={"Authorization":"Basic dTpw"}).json()=={"user":"u"}
def test_challenge(): assert b.basic_challenge_headers("app")["Cache-Control"]=="no-store"
def test_forbidden(): assert b.basic_forbidden().status_code==403
