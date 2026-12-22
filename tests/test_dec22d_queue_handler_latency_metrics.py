import asyncio,pytest
from pyweb.queue_handler_latency_metrics import *
R=[{"handler":"a","outcome":"completed","seconds":1}]
P=handler_latency_contract(2,0)
def test_clock():assert async_metric_clock(lambda:1)==1
def test_sample():assert async_metric_sample("a","completed",0,1)==R[0]
def test_async():
    rows=[];ticks=iter([0,1])
    async def handler(x):return x+1
    assert asyncio.run(instrument_async(handler,rows.append,name="a",clock=lambda:next(ticks))(1))==2
    assert rows==R
def test_contract():assert P["minimum"]==1
def test_evaluate():assert handler_latency_evaluate(R,P)["ready"]
def test_require():
    with pytest.raises(RuntimeError):handler_latency_require([],P)
def test_fleet():assert handler_latency_fleet(R,{"a":P})["a"]["ready"]
def test_failed():assert handler_latency_failed(R,{"b":P})==("b",)
def test_regression():assert handler_latency_regression(R,R)["a"]["p95_delta"]==0
def test_gate():assert handler_latency_gate(lambda:R,{"a":P})()
