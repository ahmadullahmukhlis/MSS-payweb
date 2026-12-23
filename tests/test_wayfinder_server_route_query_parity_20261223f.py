import pytest
from pyweb import wayfinder_query as m

def test_query_key():
    with pytest.raises(ValueError):m.query_key('__proto__')

def test_query_scalar():
    assert m.query_scalar(True)=='true'

def test_query_pairs():
    assert m.query_pairs({'q':['a',None,'b']})==(('q','a'),('q','b'))

def test_encode_query():
    assert m.encode_query({'q':'a b'})=='q=a+b'

def test_validate_route_url():
    with pytest.raises(ValueError):m.validate_route_url('//example.org')

def test_route_descriptor():
    assert m.route_descriptor('GET','/items')['method']=='GET'

def test_route_with_query():
    assert m.route_with_query({'method':'GET','url':'/items'},{'x':1})['url']=='/items?x=1'

def test_route_form():
    assert m.route_form({'method':'POST','url':'/items'})=={'action':'/items','method':'post'}

def test_route_method_override():
    assert m.route_method_override({'method':'DELETE','url':'/items/1'})['fields']=={'_method':'DELETE'}

def test_route_replace_query():
    assert m.route_replace_query({'method':'GET','url':'/items?q=old&p=2'},{'q':'new'})['url']=='/items?p=2&q=new'
