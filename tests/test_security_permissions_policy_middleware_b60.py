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
from pyweb.security_permissions_policy_middleware import PermissionsPolicy as C
from itertools import repeat

def test_contract_1():
    assert C(None,disabled=['camera']).value==b'camera=()'

def test_contract_2():
    assert C(None,disabled=['microphone','camera','camera']).value==b'camera=(), microphone=()'

def test_contract_3():
    assert C(None,disabled=[],self_only=['fullscreen']).value==b'fullscreen=(self)'

def test_contract_4():
    assert C(None,disabled=['camera'],self_only=['fullscreen']).value==b'camera=(), fullscreen=(self)'

def test_contract_5():
    with pytest.raises(ValueError):C(None,disabled=['camera'],self_only=['camera'])

def test_contract_6():
    with pytest.raises(ValueError):C(None,disabled='camera')

def test_contract_7():
    with pytest.raises(ValueError):C(None,disabled=repeat('camera'))

def test_contract_8():
    with pytest.raises(ValueError):C(None,disabled=['camera\n'])

def test_contract_9():
    assert run(C,disabled=['camera'],headers=[(b'Permissions-Policy',b'old')])==[(b'permissions-policy',b'camera=()')]

def test_contract_10():
    assert run(C,disabled=['camera'],scope_type='websocket')==[]
