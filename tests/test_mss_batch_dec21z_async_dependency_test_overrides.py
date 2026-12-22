from pyweb import testing_fastapi_dependency_override_context as m
from fastapi import FastAPI
import asyncio
import pytest
def dep(): return 'original'
async def original_async(): return 'original'


def test_override_async_sequence():
    assert _sequence()==[1,2]

def test_override_async_error():
    assert _error()

def test_override_async_recording():
    assert _record()==[((),{'value':2})]

def test_override_async_resource():
    assert _resource()==[1,'closed']

def test_override_async_values():
    assert _values()==[1,2]

def test_assert_async_override_value():
    assert _assert_value()==5

def test_override_forbidden_access():
    assert _forbidden()

def test_override_require_exact():
    assert m.override_require_exact(FastAPI(),{})

def test_override_missing():
    assert m.override_missing(FastAPI(),[dep])==(dep,)

def test_override_assert_calls():
    assert m.override_assert_calls(_record(),[((),{'value':2})])

def _sequence():
    async def run():
        app=FastAPI()
        with m.override_async_sequence(app,dep,[1,2]):
            fn=m.require_override(app,dep);return [await fn(),await fn()]
    return asyncio.run(run())
def _error():
    async def run():
        app=FastAPI()
        with m.override_async_error(app,dep,lambda:ValueError('test')):
            with pytest.raises(ValueError): await m.require_override(app,dep)()
        return not app.dependency_overrides
    return asyncio.run(run())
def _record():
    async def run():
        app=FastAPI()
        with m.override_async_recording(app,dep,lambda value:value) as calls:
            assert await m.require_override(app,dep)(value=2)==2
        return calls
    return asyncio.run(run())
def _resource():
    from contextlib import asynccontextmanager
    async def run():
        app=FastAPI();seen=[]
        @asynccontextmanager
        async def factory():
            try: yield 1
            finally: seen.append('closed')
        with m.override_async_resource(app,dep,factory):
            async for value in m.require_override(app,dep)(): seen.append(value)
        return seen
    return asyncio.run(run())
def _values():
    async def run():
        app=FastAPI()
        with m.override_async_values(app,{dep:1,original_async:2}):
            return [await m.require_override(app,k)() for k in (dep,original_async)]
    return asyncio.run(run())
def _assert_value():
    app=FastAPI()
    with m.override_async_value(app,dep,5): return asyncio.run(m.assert_async_override_value(app,dep,5))
def _forbidden():
    app=FastAPI()
    with m.override_forbidden_access(app,dep):
        with pytest.raises(AssertionError): asyncio.run(m.require_override(app,dep)())
    return not app.dependency_overrides
