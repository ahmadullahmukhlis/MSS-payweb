import pytest
import asyncio
async def app(scope,receive,send):
    await send({'type':'http.response.start','status':200,'headers':[]})
    await send({'type':'http.response.body','body':b'ok'})
def run(cls,headers=(),scope_type='http',raw_query=b'',**kw):
    out=[]
    async def send(m):out.append(m)
    asyncio.run(cls(app,**kw)({'type':scope_type,'headers':list(headers),'query_string':raw_query},None,send))
    return out[0]['status']
from pyweb.security_duplicate_authorization_header import UniqueAuthorization as C
def h(v):return [(b'authorization',v)]

def test_contract_1():
    assert run(C)==200

def test_contract_2():
    assert run(C,h(b'Bearer abc'))==200

def test_contract_3():
    assert run(C,h(b'Bearer abc')*2)==400

def test_contract_4():
    assert run(C,h(b''))==400

def test_contract_5():
    assert run(C,h(b'Bearer a,b'))==400

def test_contract_6():
    assert run(C,h(b'Bearer a'+bytes([0])))==400

def test_contract_7():
    assert run(C,h(b'Bearer a'+bytes([127])))==400

def test_contract_8():
    assert run(C,h(b'123'),max_bytes=3)==200

def test_contract_9():
    assert run(C,h(b'1234'),max_bytes=3)==400

def test_contract_10():
    with pytest.raises(ValueError):C(app,max_bytes=True)
