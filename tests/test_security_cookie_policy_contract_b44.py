import pytest
from starlette.responses import Response
from pyweb.security_cookie_policy_contract import CookiePolicy

def test_secure_defaults():
    r=Response();CookiePolicy('sid').set(r,'value',max_age=60)
    assert 'Secure' in r.headers['set-cookie'] and 'HttpOnly' in r.headers['set-cookie']

def test_host_prefix():
    with pytest.raises(ValueError): CookiePolicy('__host-sid',path='/app')

def test_secure_prefix():
    with pytest.raises(ValueError): CookiePolicy('__secure-sid',secure=False)

def test_domain_labels():
    with pytest.raises(ValueError): CookiePolicy('sid',domain='a..test')

def test_domain_valid():
    assert CookiePolicy('sid',domain='.example.test').domain=='.example.test'

def test_path_controls():
    with pytest.raises(ValueError): CookiePolicy('sid',path='/a\t')

def test_invalid_name_type():
    with pytest.raises(ValueError): CookiePolicy(1)

def test_value_controls():
    with pytest.raises(ValueError): CookiePolicy('sid').set(Response(),'a\n',max_age=60)

def test_age_bound():
    with pytest.raises(ValueError): CookiePolicy('sid').set(Response(),'a',max_age=2**31)

def test_scoped_delete():
    r=Response();CookiePolicy('sid',path='/app',domain='example.test').delete(r)
    h=r.headers['set-cookie'];assert all(x in h for x in ('Path=/app','Domain=example.test','Max-Age=0','Secure','HttpOnly'))
