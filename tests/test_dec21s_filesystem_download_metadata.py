import pytest
from datetime import datetime,timezone
from pyweb.filesystem_download_metadata import DownloadMetadata as D
T=datetime(2026,1,1,tzinfo=timezone.utc)
def meta(): return D.from_bytes(b"abc",T)
def test_bytes(): assert meta().size==3
def test_file(tmp_path):
    p=tmp_path/"x";p.write_bytes(b"abc");assert D.from_file(p).digest==meta().digest
def test_dict(): assert meta().as_dict()["size"]==3
def test_from_dict(): assert D.from_dict(meta().as_dict())==meta()
def test_verify(): assert meta().verify_bytes(b"abc") and not meta().verify_bytes(b"abd")
def test_conditional(): assert meta().conditional_status("GET",{"If-None-Match":meta().headers()["ETag"]})==304
def test_headers(): assert "attachment" in meta().response_headers("x.txt")["Content-Disposition"]
def test_response():
    assert meta().response(b"abc","x").body==b"abc"
    r=meta().response(b"abc","x",method="HEAD");assert r.body==b"" and r.headers["content-length"]=="3"
def test_changed(): assert meta().changed_since(D.from_bytes(b"x",T))
def test_verify_file(tmp_path):
    p=tmp_path/"x";p.write_bytes(b"abc");assert meta().verify_file(p)
