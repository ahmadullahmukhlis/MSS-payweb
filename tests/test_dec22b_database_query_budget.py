import pytest
from sqlalchemy import create_engine,text
from pyweb.database_query_budget import *
R=[{"category":"SELECT","seconds":0.5},{"category":"SELECT","seconds":1}]
def test_limit():
    with pytest.raises(ValueError):query_latency_limit(float("nan"))
def test_observe():
    with create_engine("sqlite://").connect() as c:
        ticks=iter([0,1])
        with query_latency_observe(c,clock=lambda:next(ticks)) as rows:c.execute(text("SELECT 1"))
        assert rows==[{"category":"SELECT","seconds":1}]
def test_total():assert query_latency_total(R)==1.5
def test_max():assert query_latency_maximum(R)==1
def test_slow():assert len(query_latency_slow(R,0.5))==1
def test_categories():assert query_latency_categories(R)=={"SELECT":1.5}
def test_report():assert query_latency_report(R)["count"]==2
def test_require():
    with pytest.raises(AssertionError):query_latency_require(R,total_limit=1,single_limit=1)
def test_run():
    with create_engine("sqlite://").connect() as c:assert query_latency_run(c,lambda:1)[0]==1
def test_gate():
    with create_engine("sqlite://").connect() as c:assert query_latency_gate(c,lambda:1,total_limit=0,single_limit=0)[0]==1
