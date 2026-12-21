from pyweb.http_client_registry import HttpClients
from pyweb.http_client import ServiceHttp
import pytest

@pytest.fixture
def reg():
    r=HttpClients().register_many({'a':lambda:ServiceHttp('https://example.com'),'b':lambda:ServiceHttp('https://example.org')})
    yield r
    r.clear()

def test_count(reg):
    assert reg.count()==2

def test_resolved_count(reg):
    assert reg.resolved_count()==0

def test_unresolved_count(reg):
    assert reg.unresolved_count()==2

def test_has_all(reg):
    assert reg.has_all('a','b')

def test_has_any(reg):
    assert reg.has_any('a','c')

def test_missing_names(reg):
    assert reg.missing_names('a','c')==('c',)

def test_warm_all(reg):
    assert set(reg.warm_all())=={'a','b'}

def test_warm_unresolved(reg):
    assert set(reg.warm_unresolved())=={'a','b'} and reg.warm_unresolved()=={}

def test_restart(reg):
    assert reg.restart('a') is reg.client('a')

def test_registered_factory(reg):
    assert callable(reg.registered_factory('a'))

def test_restart_releases_previous(reg):
    first=reg.client('a')
    second=reg.restart('a')
    assert first is not second and first.client.is_closed
