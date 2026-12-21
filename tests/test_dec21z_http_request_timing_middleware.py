import pytest
from pyweb.http_request_timing_middleware import RollingRequestMetrics
def store():
    clock=[0];return RollingRequestMetrics(capacity=2,window_seconds=5,clock=lambda:clock[0]),clock
def row():return {"method":"GET","route":"/items","status":200,"completed":True,"elapsed_ms":10}
def test_prune():
    m,t=store();m.observe(row());t[0]=5;assert m.snapshot()==()
def test_observe():
    m,_=store();m.observe({**row(),"secret":"x"});assert "secret" not in m.snapshot()[0]
def test_snapshot():
    m,_=store();m.observe(row());m.snapshot()[0]["route"]="changed";assert m.snapshot()[0]["route"]=="/items"
def test_report():
    m,_=store()
    for _ in range(3):m.observe(row())
    assert m.report()["dropped"]==1
def test_routes():
    m,_=store();m.observe(row());assert m.routes()[("GET","/items")]["count"]==1
def test_slo():
    m,_=store();m.observe(row());assert m.slo(maximum_ms=10,target=1)["met"]
def test_histogram():
    m,_=store();m.observe(row());assert m.histogram([10])==((10,1),(None,0))
def test_reset():
    m,_=store();m.observe(row());assert m.reset()==1 and m.snapshot()==()
def test_middleware():
    m,_=store()
    async def app(*a):pass
    assert callable(m.middleware(app))
def test_endpoint():
    from fastapi import HTTPException,Response
    m,_=store()
    with pytest.raises(HTTPException) as e:m.endpoint(lambda _:False,lambda:None)(Response(),1)
    assert e.value.status_code==403
