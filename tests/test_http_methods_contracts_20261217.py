import pytest
from pyweb import http_methods as m

@pytest.mark.parametrize("value", ["ſET", "ı", "ß", "", "GET\n"])
def test_reject_invalid_method(value):
    with pytest.raises(ValueError):
        m.normalize_method(value)

@pytest.mark.parametrize("method,status", [("HEAD", 99), ("HEAD", True), ("CONNECT", 200.0)])
def test_response_validates_status_even_without_body(method,status):
    with pytest.raises(ValueError):
        m.response_allows_body(method,status)

def test_redirect_rejects_float():
    with pytest.raises(ValueError):
        m.redirect_status(302.0)

def test_valid_methods_and_statuses():
    assert m.normalize_method("get") == "GET"
    assert m.redirect_status(308)
    assert not m.response_allows_body("CONNECT", 200)
    assert m.response_allows_body("GET", 200)
