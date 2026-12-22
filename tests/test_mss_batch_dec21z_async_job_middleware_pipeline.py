from pyweb import queue_handler_middleware_pipeline as m
import asyncio
import pytest
async def handler(v): return v*2
async def step(v,proceed): return await proceed(v+1)

def test_async_pipeline_call():
    assert asyncio.run(m.async_pipeline_call(handler,2))==4

def test_async_pipeline():
    assert asyncio.run(m.async_pipeline(handler,step)(2))==6

def test_async_transform_middleware():
    assert asyncio.run(m.async_pipeline(handler,m.async_transform_middleware(lambda v:v+1))(2))==6

def test_async_result_middleware():
    assert asyncio.run(m.async_pipeline(handler,m.async_result_middleware(lambda v:v+1))(2))==5

def test_async_authorize_middleware():
    assert asyncio.run(m.async_pipeline(handler,m.async_authorize_middleware(lambda v:True))(2))==4

def test_async_conditional_middleware():
    assert asyncio.run(m.async_pipeline(handler,m.async_conditional_middleware(lambda v:False,step))(2))==4

def test_async_tap_middleware():
    assert _tap()==[2]

def test_async_recovery_middleware():
    assert asyncio.run(m.async_pipeline(lambda v:1/0,m.async_recovery_middleware((ZeroDivisionError,),lambda e:0))(2))==0

def test_async_pipeline_batch():
    assert asyncio.run(m.async_pipeline_batch(m.async_pipeline(handler),[1,2]))==(2,4)

def test_async_pipeline_outcomes():
    assert asyncio.run(m.async_pipeline_outcomes(m.async_pipeline(handler),[2]))[0]['result']==4

def _tap():
    seen=[];asyncio.run(m.async_pipeline(handler,m.async_tap_middleware(seen.append))(2));return seen
def test_continuation_single_use():
    async def repeat(v,proceed):
        await proceed(v)
        return await proceed(v)
    with pytest.raises(RuntimeError): asyncio.run(m.async_pipeline(handler,repeat)(1))
