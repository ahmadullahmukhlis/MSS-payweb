import pytest
import asyncio
from itertools import repeat
from pyweb.security_websocket_origin_guard import WebSocketOriginGuard as C
def run(values=(),scope_type='websocket'):
    out=[]
    async def app(scope,receive,send):await send({'type':'accepted'})
    async def send(m):out.append(m)
    asyncio.run(C(app,origins=['https://example.test'])({'type':scope_type,'headers':[(b'origin',v) for v in values]},None,send))
    return out[0]['type']

def test_contract_1():
    assert run([b'https://example.test'])=='accepted'

def test_contract_2():
    assert run([b'https://EXAMPLE.test:443'])=='accepted'

def test_contract_3():
    assert run()=='websocket.close'

def test_contract_4():
    assert run([b'https://example.test']*2)=='websocket.close'

def test_contract_5():
    assert run([b'https://example.test:444'])=='websocket.close'

def test_contract_6():
    assert run([b'https://example.test:0'])=='websocket.close'

def test_contract_7():
    assert run([b'https://example.test/path'])=='websocket.close'

def test_contract_8():
    assert run(scope_type='http')=='accepted'

def test_contract_9():
    with pytest.raises(ValueError):C(None,origins=['https://user@example.test'])

def test_contract_10():
    with pytest.raises(ValueError):C(None,origins=repeat('https://example.test'))
