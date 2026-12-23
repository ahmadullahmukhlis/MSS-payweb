from pyweb.http_content_digest_sha256 import *
import io
import pytest

def test_digest_bounded_stream():
    assert digest_bounded_stream([b"a",b"b"])==(2,digest_bytes(b"ab"))

def test_digest_bounded_header():
    assert digest_bounded_header([b"a"])==digest_response_headers(b"a")

def test_digest_require_stream():
    assert digest_require_stream([b"a"],digest_header(b"a"),expected_length=1)==1

def test_digest_file_chunks():
    assert list(digest_file_chunks(io.BytesIO(b"abc"),size=2))==[b"ab",b"c"]

def test_digest_file_header():
    assert digest_file_header(io.BytesIO(b"abc"))==digest_response_headers(b"abc")

def test_digest_require_file():
    assert digest_require_file(io.BytesIO(b"abc"),digest_header(b"abc"))==3

def test_digest_json_header():
    assert digest_json_header({"a":1})==digest_response_headers(b'{"a":1}')

def test_digest_hex_to_header():
    assert digest_hex_to_header(hashlib.sha256(b"a").hexdigest())==digest_header(b"a")

def test_digest_header_hex():
    assert digest_header_hex(digest_header(b"a"))==hashlib.sha256(b"a").hexdigest()

def test_digest_verified_body():
    assert digest_verified_body([b"a",b"b"],digest_header(b"ab"))==b"ab"
