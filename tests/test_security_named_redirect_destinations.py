import pytest
from pyweb.security_redirect_origin_policy import RedirectPolicy
from pyweb.security_named_redirect_destinations import RedirectDestinations
def registry(): return RedirectDestinations(RedirectPolicy(['https://example.com']),{'receipt':('https://example.com/receipt',('id','lang'))})

def test_fixed_destination():
    assert registry().resolve('receipt')=='https://example.com/receipt'

def test_query_value():
    assert registry().resolve('receipt',{'id':'a b'}).endswith('?id=a+b')

def test_query_order():
    assert registry().resolve('receipt',{'lang':'en','id':'1'}).endswith('?id=1&lang=en')

def test_unknown_name():
    with pytest.raises(ValueError): registry().resolve('missing')

def test_unknown_parameter():
    with pytest.raises(ValueError): registry().resolve('receipt',{'next':'https://other.com'})

def test_non_string():
    with pytest.raises(ValueError): registry().resolve('receipt',{'id':1})

def test_header_controls():
    with pytest.raises(ValueError): registry().resolve('receipt',{'id':'x\ny'})

def test_foreign_origin():
    with pytest.raises(ValueError): RedirectDestinations(RedirectPolicy(['https://example.com']),{'x':('https://other.com/a',())})

def test_dot_segment():
    with pytest.raises(ValueError): RedirectDestinations(RedirectPolicy(['https://example.com']),{'x':('https://example.com/a/../b',())})

def test_embedded_query():
    with pytest.raises(ValueError): RedirectDestinations(RedirectPolicy(['https://example.com']),{'x':('https://example.com/a?x=y',())})
