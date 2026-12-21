import pytest
from pyweb.http_response_body_policy import *
def test_category(): assert body_status_category(404)==4
def test_validate():
    with pytest.raises(ValueError):body_validate("GET",204,b"a")
def test_inventory():
    with pytest.raises(ValueError):body_header_inventory({"A":"1","a":"2"})
def test_length():assert body_content_length({"Content-Length":"12"})==12
def test_framing():
    with pytest.raises(ValueError):body_validate_framing("GET",200,b"x",{"Content-Length":"2"})
def test_strip():assert body_strip_headers({"X":"a","Y":"b"},"x")=={"Y":"b"}
def test_normalize():assert body_normalized_headers("GET",200,b"ab",{})["Content-Length"]=="2"
def test_sanitize():assert body_sanitize("GET",204,b"a",{})==(b"",{})
def test_report():assert body_contract_report("HEAD",200,b"",{"Content-Length":"12"})["declared_bytes"]==12
def test_response():assert "content-length" not in body_checked_response("GET",204,b"").headers
