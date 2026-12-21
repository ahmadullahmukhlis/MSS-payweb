import asyncio,pytest
from pyweb.cache_singleflight_loader import AsyncSingleFlight
async def value(): return 7
def test_load():
    async def go(): assert await AsyncSingleFlight().load("a",value)==7
    asyncio.run(go())
def test_timeout():
    async def go(): assert await AsyncSingleFlight().load_with_timeout("a",value,1)==7
    asyncio.run(go())
def test_many():
    async def go(): assert await AsyncSingleFlight().load_many({"a":value,"b":value})=={"a":7,"b":7}
    asyncio.run(go())
def test_pending():
    async def go(): assert AsyncSingleFlight().pending()==()
    asyncio.run(go())
def test_active():
    async def go(): assert not AsyncSingleFlight().active("a")
    asyncio.run(go())
def test_remaining():
    async def go(): assert AsyncSingleFlight(3).remaining()==3
    asyncio.run(go())
def test_statistics():
    async def go():
        f=AsyncSingleFlight();gate=asyncio.Event();started=asyncio.Event()
        async def load(): started.set();await gate.wait();return 1
        a=asyncio.create_task(f.load("a",load));await started.wait()
        b=asyncio.create_task(f.load("a",load));await asyncio.sleep(0);gate.set()
        assert await a==await b==1
        assert f.statistics()=={"started":1,"joined":1,"failed":0,"pending":0}
    asyncio.run(go())
def test_wait():
    async def go(): assert await AsyncSingleFlight().wait()==()
    asyncio.run(go())
def test_cancel():
    async def go():
        f=AsyncSingleFlight();started=asyncio.Event()
        async def load(): started.set();await asyncio.Event().wait()
        t=asyncio.create_task(f.load("a",load));await started.wait()
        assert await f.cancel("a")
        with pytest.raises(asyncio.CancelledError): await t
    asyncio.run(go())
def test_close():
    async def go():
        f=AsyncSingleFlight();await f.close()
        with pytest.raises(RuntimeError): await f.load("a",value)
    asyncio.run(go())
