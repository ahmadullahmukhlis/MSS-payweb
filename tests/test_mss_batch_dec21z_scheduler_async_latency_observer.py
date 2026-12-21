from pyweb import scheduler_callback_latency_observer as m
import asyncio
import pytest
rows=[{'name':'a','status':'completed','duration_seconds':1},{'name':'a','status':'failed','duration_seconds':2}]

def test_observed_async_callback():
    assert _observe()[0]['duration_seconds']==2

def test_callback_total_duration():
    assert m.callback_total_duration(rows)==3

def test_callback_failure_ratio():
    assert m.callback_failure_ratio(rows)==0.5

def test_callback_latency_bounds():
    assert m.callback_latency_bounds(rows)==(1,2)

def test_callback_select_status():
    assert m.callback_select_status(rows,'failed')==(rows[1],)

def test_callback_latency_slo():
    assert m.callback_latency_slo(rows,maximum=1,target=0.5)['met']

def test_callback_latency_slo_by_name():
    assert m.callback_latency_slo_by_name(rows,maximum=1,target=0.5)['a']['good']==1

def test_callback_require_slo():
    assert m.callback_require_slo(rows,maximum=1,target=0.5)['met']

def test_callback_latency_histogram():
    assert m.callback_latency_histogram(rows,[1])==((1,1),(None,1))

def test_callback_latency_delta():
    assert m.callback_latency_delta(rows[:1],rows)==0.5

def _observe():
    async def callback(): return 1
    async def run():
        out=[];clock=iter([0,2]).__next__;fn=m.observed_async_callback(callback,out.append,name='a',clock=clock)
        assert await fn()==1
        return out
    return asyncio.run(run())
