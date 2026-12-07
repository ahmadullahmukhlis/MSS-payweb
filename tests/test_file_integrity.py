import pytest
from pyweb.file_integrity import *
import io
@pytest.fixture
def p(tmp_path):
    path=tmp_path/'file'
    path.write_bytes(b'a')
    return path

def test_digest_bytes():
    assert digest_bytes(b'a')==hashlib.sha256(b'a').hexdigest()

def test_digest_stream():
    assert digest_stream(io.BytesIO(b'a'))==digest_bytes(b'a')

def test_digest_file(p):
    assert digest_file(p)==digest_bytes(b'a')

def test_verify_bytes():
    assert verify_bytes(b'a',digest_bytes(b'a'))

def test_verify_file(p):
    assert verify_file(p,digest_bytes(b'a'))

def test_file_size(p):
    assert file_size(p)==1

def test_file_manifest(p):
    assert file_manifest([p])[0]['size']==1

def test_verify_manifest(p):
    assert verify_manifest(file_manifest([p]))

def test_atomic_write(p):
    assert atomic_write(p,b'b') is None and p.read_bytes()==b'b'

def test_atomic_text(p):
    assert atomic_text(p,'é') is None and p.read_text(encoding='utf-8')=='é'

def test_files_equal(p):
    assert files_equal(p,p)

def test_read_verified(p):
    assert read_verified(p,digest_bytes(b'a'))==b'a'
