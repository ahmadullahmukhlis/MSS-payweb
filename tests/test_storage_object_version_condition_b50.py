import pytest
import hashlib
from threading import Lock
from pyweb.filesystem import Storage
from pyweb.storage_object_version_condition import replace_if_digest
def sha(v):return hashlib.sha256(v).hexdigest()
@pytest.fixture
def disk(tmp_path):
    d=Storage(tmp_path);d.put('a',b'old');return d
def run(d,data=b'new',expected=sha(b'old'),**kw):return replace_if_digest(d,'a',data,expected,lock=Lock(),**kw)

def test_match(disk):
    assert run(disk) and disk.get('a')==b'new'

def test_stale(disk):
    assert not run(disk,expected=sha(b'wrong')) and disk.get('a')==b'old'

def test_uppercase(disk):
    assert run(disk,expected=sha(b'old').upper())

def test_invalid_digest(disk):
    with pytest.raises(ValueError):run(disk,expected='z'*64)

def test_new_budget(disk):
    with pytest.raises(ValueError):run(disk,data=b'long',max_bytes=3)

def test_old_budget(disk):
    with pytest.raises(ValueError):run(disk,data=b'x',max_bytes=2)
    assert disk.get('a')==b'old'

def test_exact_budget(disk):
    assert run(disk,max_bytes=3)

def test_empty(disk):
    disk.put('a',b'');assert run(disk,data=b'',expected=sha(b''),max_bytes=0)

def test_invalid_type(disk):
    with pytest.raises(ValueError):run(disk,data='new')

def test_invalid_limit(disk):
    with pytest.raises(ValueError):run(disk,max_bytes=True)
