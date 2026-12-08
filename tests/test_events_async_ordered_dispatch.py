import asyncio
from pyweb.events_async_ordered_dispatch import AsyncEventBus

def test_dispatch():
    bus=AsyncEventBus()
    async def listener(value):return value+1
    bus.listen("event",listener)
    bus.listen("event",lambda value:value*2)
    assert asyncio.run(bus.dispatch("event",3))==[4,6]
