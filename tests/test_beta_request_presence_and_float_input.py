import pytest
from pyweb.request_input import RequestInput


def test_presence_checks_validate_every_selector_even_when_short_circuiting():
    request = RequestInput({"name": "Ada"})
    with pytest.raises(ValueError, match="Expected named input key"):
        request.has_any("name", [])
    with pytest.raises(ValueError, match="Expected named input key"):
        request.has_all("absent", {})
    assert request.has_any("absent", "name")
    assert not request.has_all("absent", "name")
    assert request.has_all()
    assert not request.has_any()


@pytest.mark.parametrize("value", [10**1000, "not a number", "inf", float("nan")])
def test_invalid_float_input_has_consistent_error(value):
    with pytest.raises(ValueError, match="Expected finite input"):
        RequestInput({"amount": value}).floating("amount")


def test_valid_float_input():
    assert RequestInput({"amount": "2.5"}).floating("amount") == 2.5
