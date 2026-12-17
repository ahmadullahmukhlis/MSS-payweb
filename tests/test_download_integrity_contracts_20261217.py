import pytest
from pyweb import http_streamed_response_digest as m
import hashlib
from io import BytesIO
def digest(data=b"abc"):return hashlib.sha256(data).hexdigest()

def test_validate_digest():
    with pytest.raises(ValueError):m.validate_digest("bad")

def test_validate_budget():
    with pytest.raises(ValueError):m.validate_budget(1,0)

def test_bounded_download():
    with pytest.raises(ValueError):list(m.bounded_download([b"",b""],max_bytes=0,max_chunks=1))

def test_download_manifest():
    assert m.download_manifest([b"a",b"bc"])["sha256"]==digest()

def test_require_manifest_digest():
    with pytest.raises(ValueError):m.require_manifest_digest({"sha256":digest(b"x")},digest())

def test_verified_bytes():
    assert m.verified_bytes([b"a",b"bc"],digest())==b"abc"

def test_verified_write():
    out=[]
    with pytest.raises(ValueError):m.verified_write([b"x"],digest(),out.append)
    assert out==[]

def test_verify_expected_size():
    assert m.verify_expected_size([b"abc"],digest(),size=3)==b"abc"

def test_download_to_storage():
    class Disk:
        def put(self,n,d):return n,d
    assert m.download_to_storage(Disk(),"a",[b"abc"],digest())==("a",b"abc")

def test_verify_download_report():
    assert m.verify_download_report([b"abc"],digest())["bytes"]==3
