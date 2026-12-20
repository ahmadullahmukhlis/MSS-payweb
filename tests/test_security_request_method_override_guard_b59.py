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
from pyweb.security_request_method_override_guard import RejectMethodOverride as C

def test_contract_1():
    assert run(C)==200

def test_contract_2():
    assert run(C,[(b'X-HTTP-Method-Override',b'PUT')])==400

def test_contract_3():
    assert run(C,[(b'x-method-override',b'')])==400

def test_contract_4():
    assert run(C,[(b'x-http-method',b'GET')])==400

def test_contract_5():
    assert run(C,[(b'x-custom',b'PUT')],extra_headers=['X-Custom'])==400

def test_contract_6():
    assert run(C,raw_query=b'_method=PUT')==200

def test_contract_7():
    assert run(C,raw_query=b'%5Fmethod=PUT',query=True)==400

def test_contract_8():
    assert run(C,raw_query=b'x=1',query=True)==200

def test_contract_9():
    assert run(C,raw_query=b'_METHOD=',query=True)==400

def test_contract_10():
    with pytest.raises(ValueError):C(app,extra_headers=['bad header'])
