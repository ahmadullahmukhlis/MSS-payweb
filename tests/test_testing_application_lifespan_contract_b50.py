import pytest
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from pyweb.testing_application_lifespan_contract import test_lifespan
def run(state,**kw):
    events=[]
    @asynccontextmanager
    async def lifespan(app):
        events.append('start')
        try:yield state
        finally:events.append('stop')
    async def go():
        async with test_lifespan(FastAPI(lifespan=lifespan),**kw) as actual:
            events.append(actual)
    asyncio.run(go())
    return events

def test_legacy():
    assert run(None)==['start',None,'stop']

def test_match():
    assert run({'ready':True},expected_state={'ready':True})==['start',{'ready':True},'stop']

def test_subset():
    assert run({'a':1,'b':2},expected_state={'a':1})[1]=={'a':1,'b':2}

def test_missing():
    with pytest.raises(AssertionError):run({},expected_state={'a':1})

def test_mismatch():
    with pytest.raises(AssertionError):run({'a':2},expected_state={'a':1})

def test_non_mapping():
    with pytest.raises(AssertionError):run(None,expected_state={})

def test_empty():
    assert run({},expected_state={})==['start',{},'stop']

def test_bad_expected():
    with pytest.raises(ValueError):run({},expected_state=[])

def test_bad_keys():
    with pytest.raises(ValueError):run({},expected_state={1:2})

def test_cleanup_on_failure():
    events=[]
    @asynccontextmanager
    async def life(app):
        try:yield {}
        finally:events.append('stop')
    async def go():
        async with test_lifespan(FastAPI(lifespan=life),expected_state={'ready':True}):pass
    with pytest.raises(AssertionError):asyncio.run(go())
    assert events==['stop']
