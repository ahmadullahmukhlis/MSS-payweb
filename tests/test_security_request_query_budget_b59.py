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
from pyweb.security_request_query_budget import QueryBudget as C

def test_contract_1():
    assert run(C)==200

def test_contract_2():
    assert run(C,raw_query=b'a=1',max_bytes=3)==200

def test_contract_3():
    assert run(C,raw_query=b'a=1',max_bytes=2)==414

def test_contract_4():
    assert run(C,raw_query=b'a=1&b=2',max_fields=1)==400

def test_contract_5():
    assert run(C,raw_query=b'a=1&b=2',max_fields=2)==200

def test_contract_6():
    assert run(C,raw_query=b'a=1&b=2',max_field_bytes=3)==200

def test_contract_7():
    assert run(C,raw_query=b'a=12',max_field_bytes=3)==414

def test_contract_8():
    assert run(C,raw_query=b'a=%26b',max_fields=1)==200

def test_contract_9():
    with pytest.raises(ValueError):C(app,max_field_bytes=True)

def test_contract_10():
    with pytest.raises(ValueError):C(app,max_bytes=2,max_field_bytes=3)
