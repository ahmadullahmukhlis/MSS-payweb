from pyweb.advanced import AsyncEvents
import asyncio

def test_listen_if_missing():
    events=AsyncEvents()
    async def listener(payload): return payload+1
    events.listen('test',listener)
    assert not events.listen_if_missing('test',listener)

def test_listeners_for():
    events=AsyncEvents()
    async def listener(payload): return payload+1
    events.listen('test',listener)
    assert events.listeners_for('test')==(listener,)

def test_listener_catalog():
    events=AsyncEvents()
    async def listener(payload): return payload+1
    events.listen('test',listener)
    assert events.listener_catalog()=={'test':1}

def test_total_listener_count():
    events=AsyncEvents()
    async def listener(payload): return payload+1
    events.listen('test',listener)
    assert events.total_listener_count()==1

def test_forget_many():
    events=AsyncEvents()
    async def listener(payload): return payload+1
    events.listen('test',listener)
    assert events.forget_many(['test','other'])==1

def test_clear():
    events=AsyncEvents()
    async def listener(payload): return payload+1
    events.listen('test',listener)
    assert events.clear()==1 and events.event_names()==()

def test_dispatch_if():
    events=AsyncEvents()
    async def listener(payload): return payload+1
    events.listen('test',listener)
    assert asyncio.run(events.dispatch_if(True,'test',1))==[2]

def test_dispatch_many():
    events=AsyncEvents()
    async def listener(payload): return payload+1
    events.listen('test',listener)
    assert asyncio.run(events.dispatch_many([('test',1),('test',2)]))==[[2],[3]]

def test_dispatch_until():
    events=AsyncEvents()
    async def listener(payload): return payload+1
    events.listen('test',listener)
    assert asyncio.run(events.dispatch_until('test',1))==2

def test_dispatch_settled():
    events=AsyncEvents()
    async def listener(payload): return payload+1
    events.listen('test',listener)
    assert asyncio.run(events.dispatch_settled('test',1))=={'results':[(0,2)],'errors':{}}
