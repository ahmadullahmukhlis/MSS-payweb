import pytest
from pyweb import storage_upload_digest_validation as m
import hashlib
class Disk:
    def put_stream(self,n,chunks,*,max_bytes):
        data=b"".join(chunks)
        if len(data)>max_bytes:raise ValueError("Budget exceeded")
        return data
def digest(data=b"abc"):return hashlib.sha256(data).hexdigest()

def test_validate_sha256():
    with pytest.raises(ValueError):m.validate_sha256("bad")

def test_validate_limits():
    with pytest.raises(ValueError):m.validate_limits(-1,10)

def test_bounded_upload():
    with pytest.raises(ValueError):list(m.bounded_upload([b"a",b"b"],max_bytes=1))

def test_upload_manifest():
    assert m.upload_manifest([b"abc"],max_bytes=3)["sha256"]==digest()

def test_verify_manifest():
    assert not m.verify_manifest({"sha256":digest(),"bytes":3},digest(),expected_size=2)

def test_verified_upload_chunks():
    with pytest.raises(ValueError):list(m.verified_upload_chunks([b"abc"],digest(),max_bytes=3,expected_size=2))

def test_put_checked():
    assert m.put_checked(Disk(),"a",[b"abc"],digest(),max_bytes=3)==b"abc"

def test_buffer_verified_upload():
    assert m.buffer_verified_upload([b"a",b"bc"],digest())==b"abc"

def test_put_buffered():
    assert m.put_buffered(Disk(),"a",[b"abc"],digest())==b"abc"

def test_put_with_report():
    assert m.put_with_report(Disk(),"a",[b"abc"],digest(),max_bytes=3)["bytes"]==3
