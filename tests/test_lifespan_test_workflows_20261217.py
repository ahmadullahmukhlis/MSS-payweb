import pytest
import httpx
from pyweb import testing_application_lifespan_contract as m
import asyncio
from fastapi import FastAPI
from contextlib import asynccontextmanager
def app():
    @asynccontextmanager
    async def lifespan(a):
        yield {"ready":True}
    return FastAPI(lifespan=lifespan)

def test_state_mapping():
    assert m.state_mapping(None)=={}

def test_require_state_keys():
    with pytest.raises(AssertionError):m.require_state_keys({},["ready"])

def test_assert_state_values():
    assert m.assert_state_values({"a":1},{"a":1})=={"a":1}

def test_capture_state():
    assert asyncio.run(m.capture_state(app()))=={"ready":True}

def test_run_in_lifespan():
    assert asyncio.run(m.run_in_lifespan(app(),lambda s:s["ready"]))

def test_lifespan_scenarios():
    assert asyncio.run(m.lifespan_scenarios(app,[lambda s:1,lambda s:2]))==(1,2)

def test_assert_startup_state():
    assert asyncio.run(m.assert_startup_state(app(),{"ready":True}))["ready"]

def test_lifespan_client():
    async def run():
        async with m.lifespan_client(app()) as (client,state):assert state["ready"] and not client.is_closed
    asyncio.run(run())

def test_request_in_lifespan():
    assert asyncio.run(m.request_in_lifespan(app(),"/missing")).status_code==404

def test_lifespan_report():
    assert asyncio.run(m.lifespan_report(app()))["keys"]==("ready",)
