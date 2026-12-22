import pytest,asyncio
from starlette.datastructures import QueryParams
from pyweb.api_request_query_allowlist import *
def test_raw():
    with pytest.raises(HTTPException):query_raw_budget({"query_string":b"ab"},maximum=1)
def test_limits():
    with pytest.raises(ValueError):query_field_limits({"a":0})
def test_enforce():
    with pytest.raises(HTTPException):query_enforce_limits(QueryParams("a=ab"),{"a":1})
def test_groups():assert query_presence_groups([["a","b"]])==(frozenset(("a","b")),)
def test_together():
    with pytest.raises(HTTPException):query_require_together(QueryParams("a=1"),[["a","b"]])
def test_exclusive():
    with pytest.raises(HTTPException):query_exclude_together(QueryParams("a=1&b=2"),[["a","b"]])
def test_dependency():
    from fastapi import FastAPI,Depends
    from fastapi.testclient import TestClient
    app=FastAPI();dep=query_contract_dependency(allowed=["a","b"],together=[["a","b"]])
    @app.get("/")
    async def index(p=Depends(dep)):return dict(p)
    assert TestClient(app).get("/?a=1").status_code==400
def test_pairs():assert query_normalized_pairs(QueryParams("b=2&a=1"),allowed=["a","b"])==(("a","1"),("b","2"))
def test_fingerprint():assert query_fingerprint(QueryParams("a=1&b=2"),allowed=["a","b"])==query_fingerprint(QueryParams("b=2&a=1"),allowed=["a","b"])
def test_report():assert query_redacted_report(QueryParams("a=secret"),allowed=["a"])=={"pairs":1,"counts":{"a":1},"bytes":6}
