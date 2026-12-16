import asyncio
import pytest
from pyweb.advanced import AsyncEvents

def test_registration_validation():
    events=AsyncEvents()
    with pytest.raises(ValueError):events.listen("",lambda p:p)
    with pytest.raises(ValueError):events.listen("a",None)

def test_event_names():
    events=AsyncEvents();events.listen("a",lambda p:p)
    assert events.event_names()==("a",)

def test_listener_count():
    events=AsyncEvents();events.listen("a",lambda p:p);events.listen("a",lambda p:p)
    assert events.listener_count("a")==2

def test_has_listeners():
    events=AsyncEvents();assert not events.has_listeners("a")
    events.listen("a",lambda p:p);assert events.has_listeners("a")

def test_once():
    async def run():
        events=AsyncEvents()
        async def callback(p):return p+1
        events.listen_once("a",callback)
        assert await events.dispatch("a",1)==[2]
        assert await events.dispatch("a",1)==[]
    asyncio.run(run())
