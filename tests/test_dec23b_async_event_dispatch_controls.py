from pyweb.events_async_ordered_dispatch import *
import asyncio
def bus():
    b=AsyncEventBus();b.listen("x",lambda p:p+1);return b

def test_dispatch_isolated():
    assert asyncio.run(bus().dispatch_isolated("x",1))==[2]

def test_dispatch_until():
    assert asyncio.run(bus().dispatch_until("x",1,lambda v:v==2))==2

def test_dispatch_timeout():
    assert asyncio.run(bus().dispatch_timeout("x",1))==[2]

def test_dispatch_settled():
    assert asyncio.run(bus().dispatch_settled("x",1))==[{"ok":True,"value":2}]

def test_dispatch_concurrent():
    assert asyncio.run(bus().dispatch_concurrent("x",1))==[2]

def test_listen_unique():
    assert bus().listen_unique("x",lambda v:v)

def test_replace_listeners():
    assert bus().replace_listeners("x",[]).listener_count("x")==0

def test_listener_inventory():
    assert bus().listener_inventory()=={"x":1}

def test_dispatch_selected():
    assert asyncio.run(bus().dispatch_selected("x",1,[0]))==[2]

def test_dispatch_transform():
    assert asyncio.run(bus().dispatch_transform("x",1))==2
