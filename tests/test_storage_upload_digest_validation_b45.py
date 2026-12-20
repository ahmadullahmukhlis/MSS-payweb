import pytest
import hashlib
from pyweb.filesystem import Storage
from pyweb.storage_upload_digest_validation import put_verified
def run(d,chunks=(b'ab',),**kw):
    opts=dict(max_bytes=10);opts.update(kw)
    return put_verified(d,'a',chunks,hashlib.sha256(b'ab').hexdigest(),**opts)

def test_success(tmp_path):
    d=Storage(tmp_path);assert run(d,expected_bytes=2)==2 and d.get('a')==b'ab'

def test_multi_chunk(tmp_path):
    assert run(Storage(tmp_path),(b'a',b'b'),expected_bytes=2)==2

def test_short_rollback(tmp_path):
    d=Storage(tmp_path);d.put('a',b'old')
    with pytest.raises(ValueError):run(d,(b'a',),expected_bytes=2)
    assert d.get('a')==b'old'

def test_long_rollback(tmp_path):
    d=Storage(tmp_path);d.put('a',b'old')
    with pytest.raises(ValueError):run(d,expected_bytes=1)
    assert d.get('a')==b'old'

def test_digest_rollback(tmp_path):
    d=Storage(tmp_path);d.put('a',b'old')
    with pytest.raises(ValueError):run(d,(b'zz',))
    assert d.get('a')==b'old'

def test_no_overwrite(tmp_path):
    d=Storage(tmp_path);d.put('a',b'old')
    with pytest.raises(FileExistsError):run(d,overwrite=False)
    assert d.get('a')==b'old'

def test_new_no_overwrite(tmp_path):
    assert run(Storage(tmp_path),overwrite=False)==2

def test_invalid_chunk(tmp_path):
    with pytest.raises(TypeError):run(Storage(tmp_path),('ab',))

def test_invalid_expected(tmp_path):
    with pytest.raises(ValueError):run(Storage(tmp_path),expected_bytes=11)

def test_byte_cap(tmp_path):
    with pytest.raises(ValueError):run(Storage(tmp_path),max_bytes=1)
