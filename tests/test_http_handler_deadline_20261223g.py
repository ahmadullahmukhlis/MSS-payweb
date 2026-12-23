import asyncio
import pytest
from pyweb import http_handler_deadline as m

def test_timeout():
    async def run():
        with pytest.raises(TimeoutError):
            await m.run_with_deadline(asyncio.sleep(1), .001)
        assert m.current_deadline() is None
    asyncio.run(run())

def test_route():
    routes=m.route_deadlines({("GET","/a"):2})
    assert m.deadline_for({"method":"GET","path":"/a"},routes,1)==2
    with pytest.raises(ValueError): m.validate_timeout(float("inf"))

def test_middleware():
    async def app(s,r,w): await asyncio.sleep(1)
    async def run():
        sent=[]
        async def send(x): sent.append(x)
        await m.HandlerDeadline(app,default=.001)({"type":"http"},None,send)
        assert sent[0]["status"]==504
    asyncio.run(run())
