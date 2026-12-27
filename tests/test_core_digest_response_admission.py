import httpx
import pytest
from pyweb.http_content_digest_sha256 import *
def test_header():
    assert digest_from_headers([(b"content-digest",digest_header(b"a").encode())])==digest_header(b"a")
def test_response():
    assert digest_response(b"a").headers["content-digest"]==digest_header(b"a")
def test_verify():
    with pytest.raises(ValueError):digest_verify_response(httpx.Response(200,content=b"a"))
def test_report():
    r=httpx.Response(200,content=b"a",headers=digest_response_headers(b"a"))
    assert digest_response_report(r)["bytes"]==1
def test_body():
    assert digest_require_asgi_body([(b"content-digest",digest_header(b"a").encode())],[b"a"])==b"a"
