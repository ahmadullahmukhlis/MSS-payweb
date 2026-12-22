import pytest
from pyweb.filesystem_download_metadata import *
T=datetime(2026,1,1,tzinfo=timezone.utc);M=DownloadMetadata.from_bytes(b"a",T)
def allow(*_):return True
def test_headers():assert download_private_headers(M,"a")["Cache-Control"]=="private, no-store"
def test_read(tmp_path):
    p=tmp_path/"a";p.write_bytes(b"a");assert download_read_snapshot(p)[1]==b"a"
def test_verify():
    with pytest.raises(ValueError):download_snapshot_verify((M,b"b"),M)
def test_auth():
    with pytest.raises(PermissionError):download_authorize("a",actor=None,authorize=allow)
def test_response():assert download_private_response((M,b"a"),"a").body==b"a"
def test_authorized(tmp_path):
    p=tmp_path/"a";p.write_bytes(b"a");assert download_authorized_response(p,"a",actor=1,authorize=allow).body==b"a"
def test_confirm(tmp_path):
    p=tmp_path/"a";p.write_bytes(b"a");assert download_confirmed_response(p,"a",M,actor=1,authorize=allow).body==b"a"
def test_manifest(tmp_path):
    p=tmp_path/"a";p.write_bytes(b"a");assert download_manifest([("a",p)])["a"].size==1
def test_report():assert download_manifest_report({"a":M})["bytes"]==1
def test_changes():assert download_manifest_changes({"a":M},{})["removed"]==("a",)
