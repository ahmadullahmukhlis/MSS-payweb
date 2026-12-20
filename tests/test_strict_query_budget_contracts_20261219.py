import pytest
from pyweb import security_request_query_budget as m
from fastapi import FastAPI
from fastapi.testclient import TestClient

def test_validate_query_budget():
    with pytest.raises(ValueError):m.validate_query_budget(100,10,200,50)

def test_query_metrics():
    assert m.query_metrics(b"a=1&b=2")=={"bytes":7,"fields":2}

def test_parse_query():
    assert m.parse_query(b"a=x%20y")==(("a","x y"),)

def test_query_counts():
    assert m.query_counts([("a","1"),("a","2")])=={"a":2}

def test_duplicate_query_keys():
    assert m.duplicate_query_keys([("a","1"),("a","2")])==("a",)

def test_require_unique_query():
    with pytest.raises(ValueError):m.require_unique_query(b"a=1&a=2")

def test_query_status():
    assert m.query_status(b"a=1&a=2",unique=True)==400

def test_query_report():
    assert m.query_report(b"a=%00")["status"]==400

def test_StrictQueryBudget():
    a=FastAPI();a.add_middleware(m.StrictQueryBudget,unique=True)
    assert TestClient(a).get("/?a=1&a=2").status_code==400

def test_install_query_budget():
    a=FastAPI();assert m.install_query_budget(a) is a
