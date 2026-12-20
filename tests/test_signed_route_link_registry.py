import pytest
from pyweb.signed_urls import SignedURLs
from pyweb.signed_route_link_registry import SignedRoute, SignedRouteRegistry
def registry():
    return SignedRouteRegistry(SignedURLs(b'x'*32,scope='tests'),{'download':SignedRoute('/download',('id',),('format',)), 'other':SignedRoute('/other')})

def test_roundtrip():
    r=registry()
    assert r.verify('download',r.issue('download',{'id':'1'}))=={'id':'1'}

def test_optional_field():
    r=registry()
    assert r.verify('download',r.issue('download',{'id':'1','format':'pdf'}))['format']=='pdf'

def test_required_field():
    with pytest.raises(ValueError): registry().issue('download',{})

def test_unknown_parameter():
    with pytest.raises(ValueError): registry().issue('download',{'id':'1','secret':'x'})

def test_unknown_route():
    with pytest.raises(ValueError): registry().issue('missing',{})

def test_cross_route():
    r=registry()
    with pytest.raises(ValueError): r.verify('other',r.issue('download',{'id':'1'}))

def test_method_restriction():
    r=registry()
    with pytest.raises(ValueError): r.verify('download',r.issue('download',{'id':'1'}),method='POST')

def test_tamper():
    r=registry()
    with pytest.raises(ValueError): r.verify('download',r.issue('download',{'id':'1'}).replace('id=1','id=2'))

def test_duplicate_path():
    with pytest.raises(ValueError): SignedRouteRegistry(SignedURLs(b'x'*32,scope='tests'),{'a':SignedRoute('/a'),'b':SignedRoute('/a')})

def test_ttl_policy():
    with pytest.raises(ValueError): SignedRouteRegistry(SignedURLs(b'x'*32,scope='tests',max_ttl=60),{'a':SignedRoute('/a',ttl=61)})
