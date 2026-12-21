import io
import pytest
from pyweb import file_integrity as f
def test_stream():
    assert f.digest_stream_limited(io.BytesIO(b"abc"),3) == (f.digest_bytes(b"abc"),3)
    with pytest.raises(ValueError): f.digest_stream_limited(io.BytesIO(b"abc"),2)
def test_file(tmp_path):
    p=tmp_path/"x";p.write_bytes(b"abc");assert f.digest_file_limited(p,3)[1] == 3
def test_verify_stream(): assert f.verify_stream_limited(io.BytesIO(b"a"),f.digest_bytes(b"a"),1)
def test_multiple(): assert f.digest_multiple(b"a")["sha512"] == f.digest_bytes(b"a","sha512")
def test_verify_multiple(): assert f.verify_multiple(b"a",f.digest_multiple(b"a")) and not f.verify_multiple(b"b",f.digest_multiple(b"a"))
def test_manifest_entry(tmp_path):
    p=tmp_path/"x";p.write_bytes(b"a");assert f.manifest_entry(p,1) == {"path":str(p),"size":1,"sha256":f.digest_bytes(b"a")}
def test_total(): assert f.manifest_total_size([{"size":1},{"size":2}]) == 3
def test_verify_entry(tmp_path):
    p=tmp_path/"x";p.write_bytes(b"a");entry=f.manifest_entry(p,1);p.write_bytes(b"b");assert not f.verify_entry(entry,1)
def test_range(tmp_path):
    p=tmp_path/"x";p.write_bytes(b"abc");assert f.digest_range(p,1,2) == f.digest_bytes(b"bc")
    with pytest.raises(ValueError): f.digest_range(p,1,3)
def test_atomic(tmp_path):
    p=tmp_path/"x";p.write_bytes(b"a")
    with pytest.raises(ValueError): f.atomic_write_verified(p,b"b",f.digest_bytes(b"a"))
    assert p.read_bytes() == b"a"
    f.atomic_write_verified(p,b"b",f.digest_bytes(b"b"));assert p.read_bytes() == b"b"
