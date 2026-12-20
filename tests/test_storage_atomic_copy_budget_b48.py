import pytest
from pyweb.filesystem import Storage
from pyweb.storage_atomic_copy_budget import copy_bounded
def disk(tmp_path):
    d=Storage(tmp_path);d.put('a',b'abc');return d

def test_copy(tmp_path):
    d=disk(tmp_path);assert copy_bounded(d,'a','b',max_bytes=3)==3 and d.get('b')==b'abc'

def test_exact(tmp_path):
    d=disk(tmp_path);assert copy_bounded(d,'a','b',max_bytes=3,expected_bytes=3)==3

def test_short(tmp_path):
    d=disk(tmp_path);d.put('b',b'old')
    with pytest.raises(ValueError):copy_bounded(d,'a','b',max_bytes=4,expected_bytes=4)
    assert d.get('b')==b'old'

def test_long(tmp_path):
    d=disk(tmp_path)
    with pytest.raises(ValueError):copy_bounded(d,'a','b',max_bytes=3,expected_bytes=2)

def test_create_only(tmp_path):
    d=disk(tmp_path);assert copy_bounded(d,'a','b',max_bytes=3,overwrite=False)==3

def test_existing(tmp_path):
    d=disk(tmp_path);d.put('b',b'old')
    with pytest.raises(FileExistsError):copy_bounded(d,'a','b',max_bytes=3,overwrite=False)
    assert d.get('b')==b'old'

def test_empty(tmp_path):
    d=disk(tmp_path);d.put('a',b'');assert copy_bounded(d,'a','b',max_bytes=0,expected_bytes=0)==0

def test_same(tmp_path):
    with pytest.raises(ValueError):copy_bounded(disk(tmp_path),'a','a',max_bytes=3)

def test_invalid(tmp_path):
    with pytest.raises(ValueError):copy_bounded(disk(tmp_path),'a','b',max_bytes=3,expected_bytes=True)

def test_budget_rollback(tmp_path):
    d=disk(tmp_path);d.put('b',b'old')
    with pytest.raises(ValueError):copy_bounded(d,'a','b',max_bytes=2)
    assert d.get('b')==b'old'
