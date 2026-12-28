import asyncio
import pytest
from fastapi import FastAPI,HTTPException

from pyweb.testing_fastapi_dependency_override_context import override_value, override_values, override_sequence, override_recording, override_async_value, assert_override_count, assert_override_value, override_unavailable, override_nested, override_required, override_transaction

def test_override_values():
    app=FastAPI()
    def dep(): return 1
    with override_values(app,{dep:2}):
        assert app.dependency_overrides[dep]()==2
    assert not app.dependency_overrides


def test_override_sequence():
    app=FastAPI()
    def dep(): return 1
    with override_sequence(app,dep,[1,2]):
        assert app.dependency_overrides[dep]()==1
        assert app.dependency_overrides[dep]()==2


def test_override_recording():
    app=FastAPI()
    def dep(): return 1
    with override_recording(app,dep,lambda:3) as calls:
        assert app.dependency_overrides[dep]()==3
        assert len(calls)==1


def test_override_async_value():
    app=FastAPI()
    def dep(): return 1
    with override_async_value(app,dep,3):
        assert asyncio.run(app.dependency_overrides[dep]())==3


def test_assert_override_count():
    app=FastAPI()
    def dep(): return 1
    assert assert_override_count(app,0)


def test_assert_override_value():
    app=FastAPI()
    def dep(): return 1
    with override_value(app,dep,2):
        assert assert_override_value(app,dep,2)==2


def test_override_unavailable():
    app=FastAPI()
    def dep(): return 1
    with override_unavailable(app,dep):
        with pytest.raises(HTTPException) as e: app.dependency_overrides[dep]()
        assert e.value.status_code==503


def test_override_nested():
    app=FastAPI()
    def dep(): return 1
    with override_nested(app,{dep:lambda:1},{dep:lambda:2}):
        assert app.dependency_overrides[dep]()==2
    assert not app.dependency_overrides


def test_override_required():
    app=FastAPI()
    def dep(): return 1
    with override_required(app,dep):
        with pytest.raises(AssertionError): app.dependency_overrides[dep]()


def test_override_transaction():
    app=FastAPI()
    def dep(): return 1
    from contextlib import nullcontext
    with override_transaction(app,dep,lambda:nullcontext('resource')):
        assert list(app.dependency_overrides[dep]())==['resource']
