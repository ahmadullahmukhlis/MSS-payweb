from pyweb import http_response_vary_policy as m
from starlette.responses import Response
from starlette.datastructures import Headers
import pytest
def resp():return m.set_vary(Response(),'Accept-Language')
p={'fields':['accept-language'],'shared':True}

def test_vary_cache_contract():
    assert m.vary_cache_contract(**p)['fields']==('accept-language',)

def test_vary_cache_contract_report():
    assert m.vary_cache_contract_report(resp(),p)['ready']

def test_vary_cache_contract_require():
    assert m.vary_cache_contract_require(resp(),p).headers['vary']=='accept-language'

def test_vary_cache_contract_key():
    assert len(m.vary_cache_contract_key(resp(),Headers({'accept-language':'en'}),p))==64

def test_vary_cache_contract_digest():
    assert len(m.vary_cache_contract_digest(p))==64

def test_vary_cache_contract_verify():
    assert m.vary_cache_contract_verify(p,m.vary_cache_contract_digest(p))['shared']

def test_vary_cache_contract_apply():
    assert m.vary_cache_contract_apply(Response(),p).headers['vary']=='accept-language'

def test_vary_cache_contract_fleet():
    assert m.vary_cache_contract_fleet({'a':resp()},{'a':p})['a']['ready']

def test_vary_cache_contract_gate():
    assert m.vary_cache_contract_gate({'a':resp()},{'a':p})['a']['ready']

def test_vary_cache_contract_changes():
    assert m.vary_cache_contract_changes(p,{'fields':[],'shared':True})['removed']==('accept-language',)

