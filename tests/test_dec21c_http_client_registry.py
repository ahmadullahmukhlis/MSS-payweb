from unittest.mock import Mock
from pyweb.http_client import ServiceHttp
from pyweb.http_client_registry import HttpClients
def registry():
    client=Mock(spec=ServiceHttp)
    return HttpClients().register('api',lambda:client),client
def test_register(): assert registry()[0].has('api')
def test_has(): assert not registry()[0].has('unknown')
def test_names(): assert registry()[0].names()==('api',)
def test_resolved():
    r,c=registry(); assert not r.resolved('api');r.client('api');assert r.resolved('api')
def test_client():
    r,c=registry();assert r.client('api') is c and r.client('api') is c
def test_warm():
    r,c=registry();assert r.warm(['api'])=={'api':c}
def test_close():
    r,c=registry();r.client('api');assert r.close('api');c.close.assert_called_once()
def test_unregister():
    r,c=registry();assert r.unregister('api') and not r.has('api')
def test_close_all():
    r,c=registry();r.client('api');r.close_all();c.close.assert_called_once()
def test_catalog(): assert registry()[0].catalog()=={'api':{'resolved':False}}
