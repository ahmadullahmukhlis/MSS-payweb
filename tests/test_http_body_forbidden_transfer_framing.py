import pytest
from pyweb.http_response_body_policy import body_validate_framing,body_normalized_headers

@pytest.mark.parametrize("method,status",[("GET",103),("GET",204),("CONNECT",200)])
def test_forbidden_transfer_encoding(method,status):
    with pytest.raises(ValueError):body_validate_framing(method,status,b"",{"Transfer-Encoding":"chunked"})
    assert body_normalized_headers(method,status,b"",{"Transfer-Encoding":"chunked"})=={}

def test_head_representation_metadata():
    assert body_validate_framing("HEAD",200,b"",{"Content-Length":"12"})==b""
