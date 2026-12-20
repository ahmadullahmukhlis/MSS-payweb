import pytest
from itertools import repeat
from pyweb.http_client_origin_policy import OriginPolicy
def policy():return OriginPolicy(['https://example.test'])

def test_allowed():
    assert policy().check('https://example.test/x')

def test_default_port():
    assert policy().check('https://example.test:443/x')

def test_different_port():
    with pytest.raises(PermissionError):policy().check('https://example.test:8443')

def test_zero_port():
    with pytest.raises(ValueError):policy().check('https://example.test:0')

def test_empty_port():
    with pytest.raises(ValueError):policy().check('https://example.test:')

def test_encoded_authority():
    with pytest.raises(ValueError):policy().check('https://%65xample.test')

def test_empty_fragment():
    with pytest.raises(ValueError):policy().check('https://example.test/#')

def test_base_query():
    with pytest.raises(ValueError):OriginPolicy(['https://example.test?'])

def test_bounded():
    with pytest.raises(ValueError):OriginPolicy(repeat('https://example.test'))

def test_redirect_policy():
    with pytest.raises(ValueError):policy().request(None,'GET','https://example.test',follow_redirects=None)
