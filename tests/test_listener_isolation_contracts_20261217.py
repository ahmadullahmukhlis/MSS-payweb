import pytest
from pyweb import events_listener_payload_isolation as m
import asyncio
class Bus:
    def __init__(self):self.callbacks={}
    def listen(self,n,c):self.callbacks[n]=c

def test_validate_payload_budget():
    with pytest.raises(ValueError):m.validate_payload_budget(True)

def test_json_snapshot():
    a={"x":[1]};b=m.json_snapshot(a);b["x"].append(2);assert a=={"x":[1]}

def test_payload_bytes():
    assert m.payload_bytes({"a":1})==7

def test_isolated_callback():
    a={"x":[]};m.isolated_callback(lambda p:p["x"].append(1))(a);assert a["x"]==[]

def test_json_isolated_callback():
    with pytest.raises(ValueError):m.json_isolated_callback(lambda p:p,max_bytes=1)({"a":1})

def test_listen_json_isolated():
    b=Bus();r=m.listen_json_isolated(b,"a",lambda p:p);assert b.callbacks["a"] is r

def test_async_isolated_callback():
    async def listener(p):p.append(1);return p
    original=[];assert asyncio.run(m.async_isolated_callback(listener)(original))==[1] and original==[]

def test_listen_async_isolated():
    b=Bus();m.listen_async_isolated(b,"a",lambda p:p+1);assert asyncio.run(b.callbacks["a"](1))==2

def test_project_payload():
    assert m.project_payload({"a":1,"b":2},["a"])=={"a":1}

def test_listen_projected():
    b=Bus();m.listen_projected(b,"a",lambda p:p,["a"]);assert b.callbacks["a"]({"a":1,"b":2})=={"a":1}
