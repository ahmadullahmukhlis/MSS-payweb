import pytest
from datetime import date
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb import api_typed_query_dependency as q
def test_integer(): assert q.query_integer(minimum=1).convert("3")==3
def test_boolean(): assert q.query_boolean().convert("false") is False
def test_choice():
    assert q.query_choice(["a"]).convert("a")=="a"
    with pytest.raises(ValueError): q.query_choice(["a"]).convert("b")
def test_date(): assert q.query_date().convert("2026-01-01")==date(2026,1,1)
def test_uuid(): assert str(q.query_uuid().convert("00000000-0000-0000-0000-000000000001")).endswith("1")
def test_text():
    with pytest.raises(ValueError): q.query_text().convert("x\ny")
def test_merge():
    assert set(q.query_schema_merge({"a":q.query_text()},{"b":q.query_boolean()}))=={"a","b"}
    with pytest.raises(ValueError): q.query_schema_merge({"a":q.query_text()},{"a":q.query_text()})
def test_select(): assert list(q.query_schema_select({"a":q.query_text(),"b":q.query_text()},["b"]))==["b"]
def test_report(): assert q.query_schema_report({"a":q.query_text(required=True)})["a"]["required"]
def test_defaults():
    app=FastAPI()
    @app.get("/")
    def route(value=Depends(q.typed_query_defaults({"n":q.query_integer()},{"n":2}))): return value
    c=TestClient(app)
    assert c.get("/").json()=={"n":2}
    assert c.get("/?n=3").json()=={"n":3}
