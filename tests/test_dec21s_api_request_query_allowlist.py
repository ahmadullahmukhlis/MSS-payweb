import pytest
from decimal import Decimal
from fastapi import HTTPException
from starlette.datastructures import QueryParams
from pyweb import api_request_query_allowlist as q
def p(s): return QueryParams(s)
def test_inventory(): assert q.query_inventory(p("a=1&a=2"))==(("a","1"),("a","2"))
def test_unknown(): assert q.query_unknown(p("a=1&b=2"),["a"])==("b",)
def test_missing(): assert q.query_missing(p("a=1"),["a","b"])==("b",)
def test_select(): assert q.query_select(p("a=1&b=2"),["a"])==(("a","1"),)
def test_without(): assert q.query_without(p("a=1&b=2"),["a"])==(("b","2"),)
def test_decimal():
    assert q.query_decimal(p("a=1.25"),"a")==Decimal("1.25")
    with pytest.raises(HTTPException): q.query_decimal(p("a=NaN"),"a")
def test_csv(): assert q.query_csv(p("a=x,y"),"a")==("x","y")
def test_ip(): assert str(q.query_ip(p("a=127.0.0.1"),"a"))=="127.0.0.1"
def test_page(): assert q.query_page(p("page=2&per_page=5"))=={"page":2,"per_page":5}
def test_encode(): assert q.query_encode(p("a=1&b=2"),allowed=["b"])=="b=2"
