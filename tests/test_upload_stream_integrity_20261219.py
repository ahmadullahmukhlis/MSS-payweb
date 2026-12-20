import pytest
from pyweb import storage_upload_digest_validation as m
class Disk:
    def __init__(self):self.data={}
    def put_stream(self,n,chunks,*,max_bytes):
        raw=b"".join(chunks)
        if len(raw)>max_bytes:raise ValueError("Too large")
        self.data[n]=raw
        return len(raw)
def expected():return m.hashlib.sha256(b"abc").hexdigest()

def test_validate_digest():
    with pytest.raises(ValueError):m.validate_digest("X"*64)

def test_validate_upload_limits():
    with pytest.raises(ValueError):m.validate_upload_limits(1,0)

def test_bounded_chunks():
    with pytest.raises(ValueError):list(m.bounded_chunks([b"",b""],max_bytes=0,max_chunks=1))

def test_chunk_manifest():
    assert m.chunk_manifest([b"a",b"bc"],max_bytes=3)["sha256"]==expected()

def test_require_manifest_digest():
    with pytest.raises(ValueError):m.require_manifest_digest({"sha256":"0"*64},expected())

def test_verified_chunks():
    assert b"".join(m.verified_chunks([b"abc"],expected(),max_bytes=3))==b"abc"

def test_put_checked():
    d=Disk();m.put_checked(d,"a",[b"abc"],expected(),max_bytes=3);assert d.data["a"]==b"abc"

def test_put_authorized():
    with pytest.raises(PermissionError):m.put_authorized(Disk(),"a",[],expected(),actor=1,authorize=lambda *a:False,max_bytes=3)

def test_put_exact():
    d=Disk()
    with pytest.raises(ValueError):m.put_exact(d,"a",[b"abc"],expected(),size=4)
    assert not d.data

def test_verify_upload():
    assert m.verify_upload([b"abc"],expected(),max_bytes=3)["bytes"]==3
