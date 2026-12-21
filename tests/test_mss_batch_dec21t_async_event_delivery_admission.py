from pyweb import event_async_dispatch_policy as m
import asyncio
import pytest
def fn(v): return v+1
async def afn(v): return v+2
def bad(v): raise ValueError('failure')

def test_validate_listeners():
    assert m.validate_listeners([fn])==(fn,)

def test_dispatch_async_bounded():
    assert asyncio.run(m.dispatch_async_bounded([fn,afn],1))==(2,3)

def test_async_outcome_report():
    assert m.async_outcome_report([1,ValueError()])=={'results':((0,1),),'errors':{1:'ValueError'}}

def test_dispatch_async_report():
    assert asyncio.run(m.dispatch_async_report([fn,bad],1))['errors']=={1:'ValueError'}

def test_dispatch_async_required():
    assert asyncio.run(m.dispatch_async_required([fn],1))==(2,)

def test_dispatch_async_sequential():
    assert asyncio.run(m.dispatch_async_sequential([afn,fn],1))==(3,2)

def test_dispatch_async_timeout():
    assert asyncio.run(m.dispatch_async_timeout([fn],1,seconds=1))==(2,)

def test_dispatch_async_named():
    assert asyncio.run(m.dispatch_async_named({'a':fn},1))=={'a':2}

def test_async_failed_indices():
    assert m.async_failed_indices([1,ValueError()])==(1,)

def test_async_success_count():
    assert m.async_success_count([1,ValueError()])==1

def test_listener_budget():
    with pytest.raises(ValueError): asyncio.run(m.dispatch_async_bounded([fn,fn],1,maximum=1))
