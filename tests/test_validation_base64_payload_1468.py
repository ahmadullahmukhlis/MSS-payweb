import pytest
from pyweb.validation_base64_payload import decode_payload
def test_payload():
    assert decode_payload("")==b""
    assert decode_payload("YQ==")==b"a"
    assert decode_payload("_w==",urlsafe=True)==b"\xff"
    with pytest.raises(ValueError): decode_payload("YQ==",maximum=0)
    with pytest.raises(ValueError): decode_payload("YQ")
    with pytest.raises(ValueError): decode_payload("YR==")
