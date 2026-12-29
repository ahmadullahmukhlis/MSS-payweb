import pytest
from pyweb.request_input import RequestInput


def test_filled_field_groups_validate_every_selector():
    request = RequestInput({"name": "Ada", "blank": "", "zero": 0})
    for helper, keys in ((request.filled_any, ("name", [])), (request.filled_all, ("blank", None))):
        with pytest.raises(ValueError):
            helper(*keys)
    assert request.filled_all("name", "zero")
    assert not request.filled_all("name", "blank")
    assert request.filled_any("blank", "zero")
    assert not request.filled_any("blank", "absent")
    assert request.filled_all()
    assert not request.filled_any()
