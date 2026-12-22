import pytest
from decimal import Decimal
from fastapi import FastAPI,Depends,HTTPException
from fastapi.testclient import TestClient
from pyweb.api_typed_query_dependency import *
def test_decimal():
    assert query_decimal(places=2).convert("1.25")==Decimal("1.25")
    with pytest.raises(ValueError):query_decimal(places=2).convert("1.251")
def test_datetime():assert query_datetime().convert("2026-01-01T01:00:00+01:00").hour==0
def test_slug():
    with pytest.raises(ValueError):query_slug().convert("a--b")
def test_list():assert query_comma_list(query_integer()).convert("1,2")== (1,2)
def test_unique():
    with pytest.raises(ValueError):query_unique_values([1,1])
def test_rules():
    with pytest.raises(HTTPException):query_validate_rules({},[lambda _:False])
def test_exclusive():assert not query_mutually_exclusive("a","b")({"a":1,"b":2})
def test_requires():assert not query_requires("a","b")({"a":1})
def test_ordered():assert not query_ordered("a","b")({"a":2,"b":1})
def test_dependency():
    app=FastAPI();dep=typed_query_constrained({"a":query_integer(),"b":query_integer()},[query_ordered("a","b")])
    @app.get("/")
    async def get(values=Depends(dep)):return values
    assert TestClient(app).get("/?a=2&b=1").status_code==400
