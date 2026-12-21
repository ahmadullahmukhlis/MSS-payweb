import pytest
from pyweb import cache_json_codec as c
def test_object(): assert c.cache_object(b'{"a":1}')=={"a":1}
def test_array(): assert c.cache_array(b'[1,2]')==[1,2]
def test_require():
    assert c.cache_document_require(b'{"a":null}',["a"])=={"a":None}
    with pytest.raises(ValueError): c.cache_document_require(b'{}',["a"])
def test_defaults(): assert c.cache_document_defaults(b'{"a":2}',{"a":1,"b":3})==b'{"a":2,"b":3}'
def test_compare(): assert c.cache_document_compare(b'{"a":true}',b'{"a":1,"b":2}')=={"added":("b",),"removed":(),"changed":("a",)}
def test_update():
    assert c.cache_document_update_existing(b'{"a":1}',{"a":2})==b'{"a":2}'
    with pytest.raises(ValueError): c.cache_document_update_existing(b'{}',{"a":2})
def test_version(): assert c.cache_document_version(c.encode_versioned_document(1,2))==2
def test_upgrade():
    raw=c.encode_versioned_document(1,1)
    assert c.decode_versioned_document(c.cache_document_upgrade(raw,3,{1:lambda x:x+1,2:lambda x:x*2}),3)==4
    with pytest.raises(ValueError): c.cache_document_upgrade(raw,3,{1:lambda x:x})
def test_append(): assert c.cache_array_append(b'[1]',[2,3])==b'[1,2,3]'
def test_slice(): assert c.cache_array_slice(b'[1,2,3]',1,3)==b'[2,3]'
