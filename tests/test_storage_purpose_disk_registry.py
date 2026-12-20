import pytest
from pyweb.storage_disk_registry_provider import StorageDisks
from pyweb.storage_purpose_disk_registry import PurposeDisks
def run(**kw): return PurposeDisks(StorageDisks({'local':1,'private':2}),{'reports':'private'},**kw)

def test_mapped_disk():
    assert run().disk('reports')==2

def test_disk_name():
    assert run().name('reports')=='private'

def test_unknown_denied():
    with pytest.raises(PermissionError): run().disk('uploads')

def test_explicit_fallback():
    assert run(fallback='local').disk('uploads')==1

def test_invalid_purpose():
    with pytest.raises(ValueError): run().disk('../reports')

def test_invalid_fallback():
    with pytest.raises(ValueError): run(fallback='missing')

def test_unknown_mapping():
    with pytest.raises(ValueError): PurposeDisks(StorageDisks({'local':1}),{'reports':'missing'})

def test_empty_mapping():
    with pytest.raises(ValueError): PurposeDisks(StorageDisks({'local':1}),{})

def test_snapshot_mapping():
    b={'reports':'local'}; p=PurposeDisks(StorageDisks({'local':1}),b); b.clear()
    assert p.disk('reports')==1

def test_default_not_implicit():
    with pytest.raises(PermissionError): run().disk('local')
