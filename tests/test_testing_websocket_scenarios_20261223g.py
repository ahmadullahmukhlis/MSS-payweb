import pytest
from fastapi import FastAPI,WebSocket
from pyweb import testing_websocket_scenarios as m
def app():
    a=FastAPI()
    @a.websocket('/ws')
    async def echo(ws:WebSocket):
        await ws.accept()
        data=await ws.receive_json()
        await ws.send_json(data)
        await ws.close(code=1000)
    return a

def test_websocket_test_path():
    with pytest.raises(ValueError):m.websocket_test_path('//other')

def test_websocket_step():
    assert m.websocket_step('send_json',{'a':1})==('send_json',{'a':1})

def test_websocket_script():
    with pytest.raises(ValueError):m.websocket_script([('close',1000),('send_text','x')])

def test_websocket_assert_frame():
    with pytest.raises(AssertionError):m.websocket_assert_frame(True,1)

def test_websocket_assert_disconnect():
    from unittest.mock import Mock
    s=Mock();s.receive_text.side_effect=m.WebSocketDisconnect(1000);assert m.websocket_assert_disconnect(s,1000)==1000

def test_websocket_execute():
    with m.TestClient(app()) as c:
        with c.websocket_connect('/ws') as s:assert m.websocket_execute(s,[('send_json',{'a':1}),('receive_json',{'a':1}),('disconnect',1000)])==({'a':1},1000)

def test_websocket_scenario():
    assert m.websocket_scenario(app(),'/ws',[('send_json',1),('receive_json',1),('disconnect',1000)])==(1,1000)

def test_websocket_expect_denied():
    a=FastAPI()
    @a.websocket('/deny')
    async def deny(ws:WebSocket):await ws.close(code=1008)
    assert m.websocket_expect_denied(a,'/deny')==1008

def test_websocket_scenario_batch():
    assert m.websocket_scenario_batch(app(),{'echo':{'path':'/ws','steps':[('send_json',1),('receive_json',1)]}})=={'echo':(1,)}

def test_websocket_echo_script():
    assert m.websocket_echo_script([1])==(('send_json',1),('receive_json',1),('disconnect',1000))


def test_websocket_scenario_headers_and_subprotocol():
    from types import MappingProxyType
    a=FastAPI()
    @a.websocket("/headers")
    async def headers_endpoint(ws:WebSocket):
        await ws.accept(subprotocol="pyweb")
        await ws.send_json({"value":ws.headers["x-test"],"protocols":ws.scope["subprotocols"]})
        await ws.close(code=1000)
    headers={"X-Test":"sample"}
    frozen=MappingProxyType(headers)
    expected={"value":"sample","protocols":["pyweb"]}
    assert m.websocket_scenario(a,"/headers",[("receive_json",expected),("disconnect",1000)],
                                headers=frozen,subprotocols=["pyweb"])==(expected,1000)
    assert headers=={"X-Test":"sample"}

def test_websocket_denial_preserves_headers():
    a=FastAPI()
    @a.websocket("/deny")
    async def deny(ws:WebSocket):
        assert ws.headers["x-test"]=="sample"
        await ws.close(code=1008)
    headers={"X-Test":"sample"}
    assert m.websocket_expect_denied(a,"/deny",headers=headers)==1008
    assert headers=={"X-Test":"sample"}
    with pytest.raises(AssertionError,match="Unexpected denial code"):
        m.websocket_expect_denied(a,"/deny",headers=headers,code=1000)
