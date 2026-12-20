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
from pyweb.security_request_header_count_limit import HeaderBudget as C
H=[(b'a',b'b')]

def test_contract_1():
    assert run(C)==200

def test_contract_2():
    assert run(C,H,max_count=1)==200

def test_contract_3():
    assert run(C,H*2,max_count=1)==431

def test_contract_4():
    assert run(C,H,max_bytes=6)==200

def test_contract_5():
    assert run(C,H,max_bytes=5)==431

def test_contract_6():
    assert run(C,H,max_field_bytes=6)==200

def test_contract_7():
    assert run(C,H,max_field_bytes=5)==431

def test_contract_8():
    assert run(C,H*2,max_field_bytes=6)==200

def test_contract_9():
    with pytest.raises(ValueError):C(app,max_field_bytes=True)

def test_contract_10():
    with pytest.raises(ValueError):C(app,max_bytes=5,max_field_bytes=6)
