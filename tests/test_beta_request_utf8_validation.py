import pytest
from pyweb.request_input import RequestInput


def test_utf8_byte_budget_and_invalid_surrogate():
    request=RequestInput({"name":"کابل","invalid":chr(0xD800),"empty":""})
    assert request.string_bytes("name",maximum=8)=="کابل"
    with pytest.raises(ValueError,match="Input exceeds byte budget"):
        request.string_bytes("name",maximum=7)
    with pytest.raises(ValueError,match="Expected valid UTF-8 input"):
        request.string_bytes("invalid")
    assert request.string_bytes("empty",maximum=0)==""
