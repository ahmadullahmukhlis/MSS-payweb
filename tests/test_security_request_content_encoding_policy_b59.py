import pytest
import asyncio
async def app(scope,receive,send):
    await send({'type':'http.response.start','status':200,'headers':[]})
    await send({'type':'http.response.body','body':b'ok'})
def run(cls,headers=(),raw_query=b'',**kw):
    out=[]
    async def send(m):out.append(m)
    asyncio.run(cls(app,**kw)({'type':'http','headers':list(headers),'query_string':raw_query},None,send))
    return out[0]['status']
from pyweb.security_request_content_encoding_policy import IdentityEncodingOnly as C
def h(v):return [(b'content-encoding',v)]

def test_contract_1():
    assert run(C)==200

def test_contract_2():
    assert run(C,h(b'identity'))==200

def test_contract_3():
    assert run(C,h(b' IDENTITY '))==200

def test_contract_4():
    assert run(C,h(b'gzip'))==415

def test_contract_5():
    assert run(C,h(b'identity')*2)==415

def test_contract_6():
    assert run(C,h(b'identity,gzip'))==415

def test_contract_7():
    assert run(C,h(b'identity'+bytes([10])))==415

def test_contract_8():
    assert run(C,require_explicit=True)==415

def test_contract_9():
    assert run(C,h(b'identity'),require_explicit=True)==200

def test_contract_10():
    with pytest.raises(ValueError):C(app,require_explicit=1)
