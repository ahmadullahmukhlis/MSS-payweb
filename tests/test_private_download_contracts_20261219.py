import pytest
from pyweb import storage_private_download_response as m
from io import BytesIO
class Disk:
    def open_read(self,n):return BytesIO(b"abc")
def allow(*a):return True

def test_validate_filename():
    with pytest.raises(ValueError):m.validate_filename("../x")

def test_download_filename():
    assert m.download_filename("a/b.txt")=="b.txt"

def test_attachment_header():
    assert m.attachment_header("a b.txt").endswith("a%20b.txt")

def test_authorize_download():
    with pytest.raises(PermissionError):m.authorize_download(None,"x",allow)

def test_private_headers():
    assert m.private_headers("x",size=3)["Content-Length"]=="3"

def test_read_private():
    with pytest.raises(ValueError):m.read_private(Disk(),"x",actor=1,authorize=allow,max_bytes=2)

def test_private_snapshot_response():
    assert m.private_snapshot_response(Disk(),"x",actor=1,authorize=allow).body==b"abc"

def test_download_metadata():
    assert m.download_metadata(Disk(),"x",actor=1,authorize=allow)["bytes"]==3

def test_private_head_response():
    r=m.private_head_response(Disk(),"x",actor=1,authorize=allow);assert r.body==b"" and r.headers["content-length"]=="3"

def test_assert_private_download():
    assert m.assert_private_download(m.private_snapshot_response(Disk(),"x",actor=1,authorize=allow)).status_code==200
