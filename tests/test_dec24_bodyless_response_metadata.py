import pytest
from pyweb.http_response_body_policy import (
    body_checked_response, body_sanitize, body_normalized_headers, body_validate_framing,
    body_header_inventory,
)

@pytest.mark.parametrize("status",[200,404,500])
def test_head_sanitization_uses_representation_size(status):
    payload,headers=body_sanitize("HEAD",status,b"abc",{})
    assert payload==b""
    assert headers["Content-Length"]=="3"
    body_validate_framing("HEAD",status,payload,headers)

def test_head_explicit_metadata_preserved():
    assert body_sanitize("HEAD",200,b"abc",{"content-length":"99"})[1]["content-length"]=="99"
    assert "content-length" not in body_checked_response("HEAD",200,b"").headers

@pytest.mark.parametrize("method,status",[("HEAD",204),("GET",204),("HEAD",103),("CONNECT",200)])
def test_forbidden_length_removed(method,status):
    headers=body_normalized_headers(method,status,b"",{"Content-Length":"8","Transfer-Encoding":"chunked"})
    assert headers=={}

def test_reset_response_overrides_head_metadata():
    assert body_normalized_headers("HEAD",205,b"",{"Content-Length":"8"})=={"Content-Length":"0"}

def test_not_modified_keeps_only_representation_length():
    assert body_normalized_headers("GET",304,b"",{"Content-Length":"80","Transfer-Encoding":"chunked"})=={"Content-Length":"80"}

@pytest.mark.parametrize("headers",[
    {"bad name":"x"},{"x":"bad\r"}, {"x":"bad\x00"}, {"x":"bad\n"}, {"x":"☃"},
    {"X":"1","x":"2"}, {"x":"x"*65536},
])
def test_header_validation(headers):
    with pytest.raises(ValueError):
        body_header_inventory(headers)

def test_literal_backslash_is_not_a_control_character():
    assert body_header_inventory({"X":r"bad\r"})=={"x":r"bad\r"}

def test_valid_normal_body():
    assert body_normalized_headers("GET",200,b"abc",{"Content-Length":"8"})=={"Content-Length":"3"}
