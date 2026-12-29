import pytest
from pyweb.request_input import RequestInput


def test_required_field_inventory_is_checked_before_lookup():
    request = RequestInput({"name": "Ada", "items": [1]})
    for keys in (("absent", ""), ("name", "name"), ("absent", []), ("name",)*1001):
        with pytest.raises(ValueError, match="Invalid field selection"):
            request.require_fields(*keys)
    with pytest.raises(KeyError):
        request.require_fields("absent")
    selected = request.require_fields("name", "items")
    selected["items"].append(2)
    assert request.input("items") == [1]
    assert request.require_fields() == {}
