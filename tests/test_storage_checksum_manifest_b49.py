import pytest
from itertools import repeat
from pyweb.filesystem import Storage
from pyweb.storage_checksum_manifest import manifest,verify
@pytest.fixture
def disk(tmp_path):
    d=Storage(tmp_path);d.put('a',b'abc');d.put('b',b'de');return d

def test_size(disk):
    assert manifest(disk,['a'])['a']['size']==3

def test_verify(disk):
    assert verify(disk,manifest(disk,['a']))==[]

def test_change(disk):
    m=manifest(disk,['a']);disk.put('a',b'xyz');assert verify(disk,m)==['a']

def test_dedupe(disk):
    assert list(manifest(disk,['a','a']))==['a']

def test_empty(disk):
    assert manifest(disk,[])=={}

def test_exact_budget(disk):
    assert len(manifest(disk,['a','b'],max_bytes=5))==2

def test_overflow(disk):
    with pytest.raises(ValueError):manifest(disk,['a','b'],max_bytes=4)

def test_iterator_budget(disk):
    with pytest.raises(ValueError):manifest(disk,repeat('a'))

def test_scalar(disk):
    with pytest.raises(ValueError):manifest(disk,'a')

def test_bad_manifest(disk):
    with pytest.raises(ValueError):verify(disk,{'missing':{'size':True,'sha256':'0'*64}})
