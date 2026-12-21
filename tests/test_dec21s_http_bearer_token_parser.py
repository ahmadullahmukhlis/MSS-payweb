import pytest
from fastapi import FastAPI,Depends,HTTPException
from fastapi.testclient import TestClient
from pyweb import http_bearer_token_parser as b
def test_header(): assert b.bearer_header("abc")=="Bearer abc"
def test_headers():
    assert b.bearer_from_headers([]) is None
    with pytest.raises(ValueError): b.bearer_from_headers(["Bearer a","Bearer b"])
def test_scope(): assert b.bearer_from_scope({"headers":[(b"authorization",b"Bearer abc")]})=="abc"
def test_matches(): assert b.bearer_matches("Bearer abc","abc") and not b.bearer_matches("Bearer abc","x")
def test_challenge():
    assert b.bearer_challenge("app")=='Bearer realm="app"'
    with pytest.raises(ValueError): b.bearer_challenge("a\nb")
def test_challenge_headers(): assert b.bearer_challenge_headers("app")["Cache-Control"]=="no-store"
def test_identity(): assert b.bearer_identity("Bearer abc",lambda t:{"id":t})=={"id":"abc"}
def test_authenticate():
    with pytest.raises(HTTPException): b.bearer_authenticate("Bearer a",lambda t:None,realm="app")
def test_dependency():
    app=FastAPI()
    @app.get("/")
    def route(user=Depends(b.bearer_dependency(lambda t:t if t=="abc" else None,realm="app"))): return {"user":user}
    c=TestClient(app)
    assert c.get("/").status_code==401 and c.get("/",headers={"Authorization":"Bearer abc"}).json()=={"user":"abc"}
def test_response(): assert b.bearer_unauthorized("app").status_code==401
