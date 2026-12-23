import pytest
from pyweb import http_query_pair_contract as m

def test_query_checked_pairs():
    with pytest.raises(ValueError):m.query_checked_pairs('a=%ZZ')

def test_query_schema():
    assert m.query_schema({'a':'integer'})=={'a':'integer'}

def test_query_parse_integer():
    assert m.query_parse_integer('-2')==-2

def test_query_parse_boolean():
    with pytest.raises(ValueError):m.query_parse_boolean('yes')

def test_query_typed():
    assert m.query_typed('n=2&ok=true&tag=x&tag=y',{'n':'integer','ok':'boolean','tag':'list'})=={'n':2,'ok':True,'tag':['x','y']}

def test_query_encode_typed():
    assert m.query_encode_typed({'n':2,'ok':False},{'n':'integer','ok':'boolean'})=='n=2&ok=false'

def test_query_typed_canonical():
    assert m.query_typed_canonical('z=1&a=2',{'a':'integer','z':'boolean'})=='a=2&z=true'

def test_query_typed_changes():
    assert m.query_typed_changes('a=1','a=2',{'a':'integer'})['changed']==('a',)

def test_query_typed_digest():
    assert m.query_typed_digest('a=1',{'a':'boolean'})==m.query_typed_digest('a=true',{'a':'boolean'})

def test_query_require_unchanged():
    with pytest.raises(ValueError):m.query_require_unchanged('a=1','a=2',{'a':'integer'},['a'])
