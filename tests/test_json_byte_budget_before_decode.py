import pytest
from pyweb.json_serialization import strict_loads, load_object, load_array

@pytest.mark.parametrize("parser", [strict_loads, load_object, load_array])
def test_oversized_bytes_rejected_before_utf8_decoding(parser):
    with pytest.raises(ValueError, match="byte budget"):
        parser(b"\xff" * 10, max_bytes=2)

def test_valid_utf8_at_exact_byte_budget():
    raw = '{"name":"é"}'.encode("utf-8")
    assert load_object(raw, max_bytes=len(raw)) == {"name": "é"}
    with pytest.raises(ValueError, match="byte budget"):
        load_object(raw, max_bytes=len(raw)-1)

def test_invalid_utf8_within_budget_remains_invalid():
    with pytest.raises(UnicodeDecodeError):
        strict_loads(b"\xff", max_bytes=1)
