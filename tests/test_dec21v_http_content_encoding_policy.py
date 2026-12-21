import pytest
from pyweb.http_content_encoding_policy import *
def test_weights(): assert accept_encoding_weights("gzip;q=0.5")["gzip"]==0.5
def test_quality(): assert accept_encoding_quality(accept_encoding_weights("*;q=0"),"identity")==0
def test_acceptable(): assert acceptable_encodings("gzip;q=0")==("identity",)
def test_negotiate(): assert negotiate_encoding("gzip, identity;q=0")=="gzip"
def test_required():
    with pytest.raises(ValueError): require_acceptable_encoding("*;q=0")
def test_vary(): assert encoding_vary("Origin")=="Origin, Accept-Encoding"
def test_body(): assert negotiated_body(b"a","gzip",minimum=2)==(b"a","identity")
def test_headers(): assert "Content-Encoding" not in negotiated_headers({"content-encoding":"gzip"},"identity",1)
def test_response():
    data,headers=encode_negotiated_response(b"a"*300,"gzip")
    assert headers["Content-Encoding"]=="gzip" and gzip_decode(data)==b"a"*300
def test_report(): assert negotiation_report("*;q=0")["selected"] is None
