import pytest
from pyweb.request_input import RequestInput


@pytest.mark.parametrize("key", [None, [], {}, 1, ""])
def test_request_input_rejects_invalid_key_types(key):
    value = RequestInput({"name": "Ada"})
    for method in (value.input, value.has, value.filled, value.only, value.except_keys):
        with pytest.raises(ValueError, match="Expected named input key"):
            method(key)


def test_request_input_projection_preserves_defaults_and_isolation():
    value = RequestInput({"name": "Ada", "items": [1]})
    assert value.input("unknown", 5) == 5
    projection = value.only("items")
    projection["items"].append(2)
    assert value.input("items") == [1]
    assert value.except_keys("name") == {"items": [1]}
