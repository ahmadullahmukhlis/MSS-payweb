import pytest
from pyweb.http_streamed_response_digest import *
def test_validate():
    with pytest.raises(ValueError):manifest_validate({})
def test_matches():assert manifest_matches(manifest_from_bytes(b"x"),manifest_from_bytes(b"x"))
def test_require():
    with pytest.raises(ValueError):manifest_require(manifest_from_bytes(b"x"),manifest_from_bytes(b"y"))
def test_bytes():assert manifest_from_bytes(b"x")["bytes"]==1
def test_file(tmp_path):
    p=tmp_path/"a";p.write_bytes(b"xy")
    assert manifest_from_file(p,chunk_size=1)["chunks"]==2
def test_verify_file(tmp_path):
    p=tmp_path/"a";p.write_bytes(b"x")
    assert manifest_verify_file(p,manifest_from_bytes(b"x"))["bytes"]==1
def test_atomic(tmp_path):
    p=tmp_path/"a";p.write_bytes(b"old")
    with pytest.raises(ValueError):verified_atomic_download(p,[b"x"],"0"*64)
    assert p.read_bytes()==b"old"
def test_budget():assert not manifest_budget_report(manifest_from_bytes(b"x"),max_bytes=0,max_chunks=1)["fits"]
def test_require_budget():
    with pytest.raises(ValueError):manifest_require_budget(manifest_from_bytes(b"x"),max_bytes=0,max_chunks=1)
def test_write():
    output=[]
    assert verified_manifest_write([b"x"],manifest_from_bytes(b"x"),output.append)==1 and output==[b"x"]
