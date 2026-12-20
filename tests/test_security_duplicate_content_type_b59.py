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
from pyweb.security_duplicate_content_type import UniqueContentType as C
def h(v):return [(b'content-type',v)]

def test_contract_1():
    assert run(C)==200

def test_contract_2():
    assert run(C,h(b'application/json'))==200

def test_contract_3():
    assert run(C,h(b'text/plain')*2)==400

def test_contract_4():
    assert run(C,h(b' '))==400

def test_contract_5():
    assert run(C,h(b'text/plain'+bytes([10])))==400

def test_contract_6():
    assert run(C,h(b'text/plain'+bytes([127])))==400

def test_contract_7():
    assert run(C,h(b'text/plain; charset=utf-8'))==200

def test_contract_8():
    assert run(C,h(b'text/plain'),max_bytes=10)==200

def test_contract_9():
    assert run(C,h(b'text/plain'),max_bytes=9)==400

def test_contract_10():
    with pytest.raises(ValueError):C(app,max_bytes=0)
