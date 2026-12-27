import pytest
from pyweb.attribute_casts import base64url_bytes

def test_base64url():
    assert base64url_bytes("_w", maximum=1) == b"\xff"
    assert base64url_bytes("", maximum=0) == b""

@pytest.mark.parametrize("value", ["_x", "_w=", "/w", "a", 1])
def test_invalid_base64url(value):
    with pytest.raises(ValueError):
        base64url_bytes(value)

def test_budget():
    with pytest.raises(ValueError):
        base64url_bytes("YWJj", maximum=2)
