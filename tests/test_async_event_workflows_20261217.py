import pytest
from pyweb import events_async_ordered_dispatch as m
import asyncio
def bus():
    b=m.AsyncEventBus();b.listen("a",lambda p:p+1);return b

def test_event_names():
    assert bus().event_names()==("a",)

def test_listeners():
    assert len(bus().listeners("a"))==1

def test_listener_count():
    assert bus().listener_count("b")==0

def test_remove_listener():
    b=bus();assert b.remove_listener("a",b.listeners("a")[0]) and not b.event_names()

def test_listen_once():
    b=m.AsyncEventBus();b.listen_once("a",lambda p:1);assert asyncio.run(b.dispatch("a"))==[1] and asyncio.run(b.dispatch("a"))==[]

def test_listen_many():
    b=bus();assert b.listen_many("a",[lambda p:p])==1 and b.listener_count("a")==2

def test_clear_listeners():
    b=bus();assert b.clear_listeners("a")==1 and b.listener_count("a")==0

def test_dispatch_required():
    with pytest.raises(LookupError):asyncio.run(bus().dispatch_required("b"))

def test_dispatch_batch():
    assert asyncio.run(bus().dispatch_batch([("a",1),("a",2)]))==([2],[3])

def test_dispatch_report():
    assert asyncio.run(bus().dispatch_report("a",1))["results"]==[2]
