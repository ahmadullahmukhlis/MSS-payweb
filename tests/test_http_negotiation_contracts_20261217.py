import pytest
from decimal import Decimal
from pyweb import http_negotiation as n

@pytest.mark.parametrize("header", ["text/plain;q=0.1;q=0.9", "gzip;q=1;Q=0", "gzip;q=0.١", "gzip;q=0.1234", "gzip;q=1.1"])
def test_reject_invalid_quality(header):
    with pytest.raises(ValueError):
        n.parse_preferences(header)

def test_quality_with_whitespace():
    assert n.media_quality("text/plain; q = 0.5", "text/plain") == Decimal("0.5")

@pytest.mark.parametrize("header", ["", "   "])
def test_empty_accept_encoding(header):
    assert n.encoding_quality(header,"gzip") == 0
    assert n.encoding_quality(header,"identity") == 1

def test_missing_accept_encoding():
    assert n.encoding_quality(None,"gzip") == 1

def test_specific_exclusion_overrides_wildcard():
    assert n.negotiate_media("*/*;q=1,text/plain;q=0",["text/plain","application/json"]) == "application/json"
