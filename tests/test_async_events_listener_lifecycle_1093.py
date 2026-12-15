import asyncio
from pyweb.advanced import AsyncEvents

def test_async_listener_snapshot():
    events=AsyncEvents()
    async def first(payload):
        events.forget("event",second)
        return payload
    async def second(payload):return payload+1
    events.listen("event",first)
    events.listen("event",second)
    assert asyncio.run(events.dispatch("event",1))==[1,2]
    assert asyncio.run(events.dispatch("event",1))==[1]
    assert events.forget("event")==1
    assert asyncio.run(events.dispatch("event"))==[]
