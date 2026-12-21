import pytest
from pyweb.http_memory_range_response import *
def test_limit():
    with pytest.raises(ValueError):response_byte_limit(b"aa",1)
def test_headers():assert response_request_headers([(b"range",b"bytes=0-0")])=={"range":"bytes=0-0"}
def test_method():
    with pytest.raises(ValueError):response_request_method({"type":"http","method":"POST"})
def test_scope():assert bytes_response_scope(b"abc",{"type":"http","method":"GET","headers":[(b"range",b"bytes=0-0")]}).status_code==206
def test_authorize():
    with pytest.raises(PermissionError):bytes_response_authorized(b"x",actor=None,authorize=lambda *_:True,resource="a")
def test_loaded():
    with pytest.raises(PermissionError):bytes_response_loaded(lambda _:pytest.fail("loaded"),actor=1,authorize=lambda *_:False,resource="a")
def test_policy():
    with pytest.raises(ValueError):response_cache_policy("public")
def test_private():assert bytes_response_private(b"x").headers["cache-control"]=="private, no-store"
def test_name():assert response_attachment_name("a b.txt").endswith("a%20b.txt")
def test_attachment():assert bytes_response_attachment(b"x","a.txt").headers["content-disposition"].endswith("a.txt")
