import httpx
import pytest
from pyweb.http_api_contract_testing import *
from pyweb.http_content_digest_sha256 import digest_header
def test_exact():
    with pytest.raises(AssertionError):assert_response_json_exact(httpx.Response(200,json={"a":True}),{"a":1})
def test_count():
    assert assert_response_json_count(httpx.Response(200,json=[1]),1)==[1]
def test_length():
    assert_response_content_length(httpx.Response(200,content=b"a"))
def test_digest():
    assert_response_digest(httpx.Response(200,content=b"a",headers={"Content-Digest":digest_header(b"a")}))
def test_status():
    with pytest.raises(AssertionError):assert_response_status_in(httpx.Response(404),[200,201])
