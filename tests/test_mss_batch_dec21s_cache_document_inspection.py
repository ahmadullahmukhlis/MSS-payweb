from pyweb import cache_json_codec as m
import pytest
data=b'{"a":1,"b":null}'

def test_cache_document_keys():
    assert m.cache_document_keys(data)==('a','b')

def test_cache_document_has():
    assert m.cache_document_has(data,'b')

def test_cache_document_missing():
    assert m.cache_document_missing(data,['a','c'])==('c',)

def test_cache_document_require():
    assert m.cache_document_require(data,['b'])=={'b':None}

def test_cache_document_defaults():
    assert m.cache_document_defaults(data,{'b':2,'c':3})==b'{"a":1,"b":null,"c":3}'

def test_cache_document_select():
    assert m.cache_document_select(data,['b','c'])==b'{"b":null}'

def test_cache_document_compare():
    assert m.cache_document_compare(data,b'{"a":2,"c":3}')=={'added':('c',),'removed':('b',),'changed':('a',)}

def test_cache_document_transform():
    assert m.cache_document_transform(data,lambda r:r['a'])==b'1'

def test_cache_document_validate():
    assert m.cache_document_validate(data,lambda r:r['a']==1)=={'a':1,'b':None}

def test_cache_document_report():
    assert m.cache_document_report(data)['type']=='dict'

def test_reject_missing():
    with pytest.raises(ValueError): m.cache_document_require(data,['missing'])
