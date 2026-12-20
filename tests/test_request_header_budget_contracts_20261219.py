import pytest
from pyweb import security_request_header_count_limit as m
from fastapi import FastAPI
from fastapi.testclient import TestClient

def test_validate_budget():
    with pytest.raises(ValueError):m.validate_budget(True,100,50)

def test_header_size():
    assert m.header_size(b"x",b"abc")==8

def test_header_metrics():
    assert m.header_metrics([(b"x",b"abc")])=={"count":1,"bytes":8,"largest":8}

def test_budget_report():
    assert m.budget_report([(b"x",b"12345")],max_field_bytes=9)["exceeded"]==("largest",)

def test_header_names():
    assert m.header_names([(b"X",b"a"),(b"x",b"b")])==(b"x",)

def test_header_counts():
    assert m.header_counts([(b"X",b"a"),(b"x",b"b")])=={b"x":2}

def test_require_header_budget():
    from fastapi import HTTPException
    with pytest.raises(HTTPException):m.require_header_budget([(b"x",b"a")]*2,max_count=1)

def test_header_budget_dependency():
    import asyncio
    from starlette.requests import Request
    with pytest.raises(Exception) as e:asyncio.run(m.header_budget_dependency(max_count=1)(Request({"type":"http","headers":[(b"x",b"a")]*2})))
    assert e.value.status_code==431

def test_StrictHeaderBudget():
    a=FastAPI();a.add_middleware(m.StrictHeaderBudget,max_field_bytes=200)
    assert TestClient(a).get("/",headers={"x-long":"a"*201}).status_code==431

def test_install_header_budget():
    a=FastAPI();assert m.install_header_budget(a) is a
