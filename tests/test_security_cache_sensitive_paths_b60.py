import pytest
import asyncio
def run(cls,*,path='/account',scope_type='http',headers=(),**kw):
    out=[]
    async def app(scope,receive,send):
        await send({'type':'http.response.start','status':200,'headers':list(headers)})
        await send({'type':'http.response.body','body':b'ok'})
    async def send(message):out.append(message)
    asyncio.run(cls(app,**kw)({'type':scope_type,'path':path},None,send))
    return out[0]['headers']
from pyweb.security_cache_sensitive_paths import SensitiveCachePolicy as C
from itertools import repeat
def h(**kw):return run(C,paths=['/account'],**kw)

def test_contract_1():
    assert dict(h())[b'cache-control']==b'private, no-store'

def test_contract_2():
    assert dict(h(path='/account/history'))[b'pragma']==b'no-cache'

def test_contract_3():
    assert h(path='/accounts')==[]

def test_contract_4():
    assert h(scope_type='websocket')==[]

def test_contract_5():
    assert b'cdn-cache-control' not in dict(h(headers=[(b'cdn-cache-control',b'public')]))

def test_contract_6():
    assert b'age' not in dict(h(headers=[(b'Age',b'5')]))

def test_contract_7():
    assert b'etag' in dict(h(headers=[(b'etag',b'x')]))

def test_contract_8():
    assert b'etag' not in dict(h(headers=[(b'etag',b'x')],clear_validators=True))

def test_contract_9():
    with pytest.raises(ValueError):C(None,paths=repeat('/a'))

def test_contract_10():
    with pytest.raises(ValueError):C(None,paths=['/a?b'])
