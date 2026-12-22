import asyncio,pytest
from pyweb.event_listener_priorities import *
async def plus(v):return v+1
def make():
    e=PriorityEvents();e.listen("x",plus,once=True);return e
def test_candidates():assert len(priority_async_candidates(make(),"x"))==1
def test_claim():
    e=make();t,v=priority_async_candidates(e,"x")[0];assert priority_async_claim(e,t,v);assert not priority_async_claim(e,t,v)
def test_invoke():assert asyncio.run(priority_async_invoke(plus,1))==2
def test_dispatch():assert asyncio.run(priority_async_dispatch(make(),"x",1))==[2]
def test_until():assert asyncio.run(priority_async_until(make(),"x",1))==2
def test_settled():assert asyncio.run(priority_async_settled(make(),"x",1))["results"]==((1,2),)
def test_timeout():assert asyncio.run(priority_async_timeout(make(),"x",1,seconds=1))==[2]
def test_auth():
    with pytest.raises(PermissionError):asyncio.run(priority_async_authorized(make(),"x",1,actor=None,authorize=lambda *_:True))
def test_service():assert asyncio.run(priority_async_service(make(),"x")(1))==[2]
def test_batch():assert asyncio.run(priority_async_batch(make(),[("x",1),("x",2)]))==([2],[])
