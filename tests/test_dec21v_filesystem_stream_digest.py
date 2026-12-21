import pytest
from io import BytesIO
from pyweb import filesystem_stream_digest as d
def test_bytes(): assert d.digest_bytes(b"a").size==1
def test_file(tmp_path):
    p=tmp_path/"x";p.write_bytes(b"a");assert d.digest_file(p)==d.digest_bytes(b"a")
def test_doc(): assert d.digest_document(d.digest_bytes(b"a"))["size"]==1
def test_from(): assert d.digest_from_document(d.digest_document(d.digest_bytes(b"a")))==d.digest_bytes(b"a")
def test_match(): assert not d.digest_matches(d.digest_bytes(b"a"),d.digest_bytes(b"b"))
def test_require():
    with pytest.raises(ValueError): d.require_stream_digest(BytesIO(b"a"),d.digest_bytes(b"b"))
def test_chunks(): assert d.digest_chunks([b"a",b"b"])==d.digest_bytes(b"ab")
def test_inventory(tmp_path):
    p=tmp_path/"x";p.write_bytes(b"ab")
    with pytest.raises(ValueError): d.digest_file_inventory([p],maximum_bytes=1)
def test_documents(): assert d.digest_inventory_documents({"a":d.digest_bytes(b"a")})["a"]["size"]==1
def test_changes(): assert d.digest_inventory_changes({"a":d.digest_bytes(b"a")},{"a":d.digest_bytes(b"b")})["changed"]==("a",)
