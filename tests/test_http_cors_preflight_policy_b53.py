import pytest
from itertools import repeat
from pyweb.http_cors_preflight_policy import CorsPolicyProvider
def p(**kw):return CorsPolicyProvider(['https://example.test'],**kw)

def test_default():
    assert p().options['allow_methods']==['GET']

def test_methods():
    assert p(methods=['POST','POST']).options['allow_methods']==['POST']

def test_headers():
    assert p(headers=['Authorization']).options['allow_headers']==['Authorization']

def test_credentials():
    assert p(credentials=True).options['allow_credentials']

def test_invalid_method():
    with pytest.raises(ValueError):p(methods=['GET POST'])

def test_invalid_header():
    with pytest.raises(ValueError):p(headers=['bad header'])

def test_wildcard_origin():
    with pytest.raises(ValueError):CorsPolicyProvider(['*'])

def test_invalid_port():
    with pytest.raises(ValueError):CorsPolicyProvider(['https://example.test:0'])

def test_empty_query():
    with pytest.raises(ValueError):CorsPolicyProvider(['https://example.test?'])

def test_bounded():
    with pytest.raises(ValueError):CorsPolicyProvider(repeat('https://example.test'))
