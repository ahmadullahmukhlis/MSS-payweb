import pytest
from pyweb.http_multipart_mixed_response import *
def parts():return [make_part("a","text/plain",b"hello"),make_part("b","text/plain",b"world")]
def test_size():
    assert multipart_wire_size(parts(),"abc")==len(b"".join(multipart_chunks(parts(),"abc")))
def test_budget():
    with pytest.raises(ValueError):prepare_multipart(parts(),max_wire_bytes=10)
def test_stream():
    assert int(multipart_stream_response(parts()).headers["content-length"])>10
def test_manifest():
    assert multipart_manifest(parts())[0]["bytes"]==5
def test_select():
    assert [p.identity for p in multipart_select(parts(),["b","a"])]==["b","a"]
