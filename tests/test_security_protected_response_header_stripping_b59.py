import pytest
import asyncio
from itertools import repeat
from pyweb.security_protected_response_header_stripping import ServerHeaderPolicy as C
def run(response_headers,scope_type='http',**kw):
    output=[]
    async def app(scope,receive,send):
        await send({'type':'http.response.start','status':200,'headers':response_headers})
        await send({'type':'http.response.body','body':b'ok'})
    async def send(m):output.append(m)
    asyncio.run(C(app,**kw)({'type':scope_type},None,send))
    return output

def test_contract_1():
    assert run([(b'server',b'x')])[0]['headers']==[]

def test_contract_2():
    assert run([(b'Server',b'x'),(b'SERVER',b'y')])[0]['headers']==[]

def test_contract_3():
    assert run([(b'x-powered-by',b'x'),(b'x-aspnet-version',b'y')])[0]['headers']==[]

def test_contract_4():
    assert run([(b'set-cookie',b'a'),(b'set-cookie',b'b')])[0]['headers']==[(b'set-cookie',b'a'),(b'set-cookie',b'b')]

def test_contract_5():
    original=[(b'x-custom',b'x'),(b'X-CUSTOM',b'y'),(b'set-cookie',b'a'),(b'set-cookie',b'b')]
    result=run(original,headers=['X-Custom'])
    assert result[0]['headers']==[(b'set-cookie',b'a'),(b'set-cookie',b'b')]
    assert len(original)==4
    assert result[0]['status']==200 and result[1]['body']==b'ok'

def test_contract_6():
    assert run([(b'server',b'x')],scope_type='websocket')[0]['headers']==[(b'server',b'x')]

def test_contract_7():
    assert run([])[1]['body']==b'ok'

def test_contract_8():
    with pytest.raises(ValueError):C(None,headers='server')

def test_contract_9():
    with pytest.raises(ValueError):C(None,headers=['bad header'])

def test_contract_10():
    with pytest.raises(ValueError):C(None,headers=repeat('server'))
