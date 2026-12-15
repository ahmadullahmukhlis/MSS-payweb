import asyncio
from pyweb.advanced import AsyncEvents
def test_async_callable_listener():
    class Listener:
        async def __call__(self,value):return value+1
    events=AsyncEvents()
    events.listen("event",Listener())
    assert asyncio.run(events.dispatch("event",1))==[2]
