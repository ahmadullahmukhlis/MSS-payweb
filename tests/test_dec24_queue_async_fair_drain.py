import asyncio
import pytest
from pyweb.queue_worker_bounded_drain import (
    drain_async_fair,drain_async_fair_authorized,drain_fair_validate,
)

class Queue:
    def __init__(self,name,remaining,log):
        self.name,self.remaining,self.log=name,remaining,log

    async def once(self):
        self.log.append(self.name)
        if self.remaining:
            self.remaining-=1
            return True
        return False

def test_fair_order_and_global_limit():
    log=[]
    result=asyncio.run(drain_async_fair({"a":Queue("a",10,log),"b":Queue("b",10,log)},max_iterations=3))
    assert log==["a","b","a"]
    assert drain_fair_validate(result)=={"counts":{"a":2,"b":1},"idle":(),"reason":"limit"}

def test_idle_queue_removed():
    log=[]
    result=asyncio.run(drain_async_fair({"a":Queue("a",0,log),"b":Queue("b",2,log)}))
    assert log==["a","b","b","b"]
    assert result=={"counts":{"a":0,"b":2},"idle":("a","b"),"reason":"idle"}

def test_deadline_prevents_next_admission():
    log=[]
    ticks=iter([0,0,2])
    result=asyncio.run(drain_async_fair({"a":Queue("a",2,log)},max_seconds=1,clock=lambda:next(ticks)))
    assert result["reason"]=="deadline"
    assert log==["a"]

def test_async_cancellation_callback_and_observer():
    log=[]
    observed=[]
    async def observer(key,local,total):
        observed.append((key,local,total))
    async def cancelled():
        return bool(observed)
    result=asyncio.run(drain_async_fair({"a":Queue("a",2,log)},cancelled=cancelled,on_processed=observer))
    assert result["reason"]=="cancelled"
    assert observed==[("a",1,1)]

def test_all_authorized_before_work():
    log=[]
    async def authorize(actor,key):
        return key=="a"
    with pytest.raises(PermissionError):
        asyncio.run(drain_async_fair_authorized({"a":Queue("a",1,log),"b":Queue("b",1,log)},actor="user",authorize=authorize))
    assert not log

def test_registry_snapshot_during_observation():
    log=[]
    queues={"a":Queue("a",1,log),"b":Queue("b",1,log)}
    async def observer(*args):
        queues.clear()
    result=asyncio.run(drain_async_fair(queues,on_processed=observer))
    assert result["counts"]=={"a":1,"b":1}

def test_invalid_result():
    class Bad:
        async def once(self):
            return 1
    with pytest.raises(TypeError):
        asyncio.run(drain_async_fair({"a":Bad()}))
