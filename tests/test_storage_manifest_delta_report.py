import pytest
from pyweb.storage_manifest_delta_report import manifest_delta
def row(size=1,digest='a'): return {'size':size,'sha256':digest*64}

def test_added():
    assert manifest_delta({}, {'a':row()})['added']==('a',)

def test_removed():
    assert manifest_delta({'a':row()}, {})['removed']==('a',)

def test_checksum_change():
    assert manifest_delta({'a':row()},{'a':row(digest='b')})['changed']==('a',)

def test_size_change():
    assert manifest_delta({'a':row()},{'a':row(2)})['changed']==('a',)

def test_unchanged():
    assert manifest_delta({'a':row()},{'a':row()})['unchanged']==('a',)

def test_net_bytes():
    assert manifest_delta({'a':row(3)},{'b':row(1)})['net_bytes']==-2

def test_ordered():
    assert manifest_delta({}, {'z':row(),'a':row()})['added']==('a','z')

def test_invalid_hash():
    with pytest.raises(ValueError): manifest_delta({}, {'a':row(digest='x')})

def test_negative_size():
    with pytest.raises(ValueError): manifest_delta({}, {'a':row(-1)})

def test_inventory_limit():
    with pytest.raises(ValueError): manifest_delta({}, {'a':row(),'b':row()},maximum=1)
