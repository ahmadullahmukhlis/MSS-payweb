import pytest
from pyweb import testing_application_lifespan_contract as m
import asyncio
from fastapi import FastAPI
from contextlib import asynccontextmanager
def app():
    events=[]
    @asynccontextmanager
    async def lifespan(app):
        events.append("start")
        try:yield {"ready":True}
        finally:events.append("stop")
    return FastAPI(lifespan=lifespan),events

def test_validate_application():
    with pytest.raises(TypeError):m.validate_application(None)

def test_validate_cycles():
    with pytest.raises(ValueError):m.validate_cycles(True)

def test_lifespan_state():
    assert m.lifespan_state(None)=={}

def test_require_state_keys():
    with pytest.raises(AssertionError):m.require_state_keys({},["ready"])

def test_capture_lifespan():
    a,e=app();assert asyncio.run(m.capture_lifespan(a,keys=["ready"]))=={"ready":True} and e==["start","stop"]

def test_run_in_lifespan():
    a,e=app()
    async def check(state):return state["ready"]
    assert asyncio.run(m.run_in_lifespan(a,check)) is True

def test_repeat_lifespan():
    a,e=app();assert len(asyncio.run(m.repeat_lifespan(a)))==2 and e==["start","stop"]*2

def test_lifespan_http():
    a,e=app()
    async def check(c):return (await c.get("/missing")).status_code
    assert asyncio.run(m.lifespan_http(a,check))==404 and e==["start","stop"]

def test_assert_cleanup_on_error():
    a,e=app()
    async def fail(s):raise RuntimeError()
    assert asyncio.run(m.assert_cleanup_on_error(a,fail,lambda:e==["start","stop"]))

def test_lifespan_cycle_report():
    a,e=app();assert asyncio.run(m.lifespan_cycle_report(a))["state_keys"]==(("ready",),("ready",))
