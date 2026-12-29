import pytest
from pyweb.request_input import RequestInput


@pytest.mark.parametrize("records", [[{"": 1}], [{1: "value"}], [None], [{str(i): i for i in range(1001)}]])
def test_record_arrays_enforce_named_bounded_objects(records):
    with pytest.raises(ValueError, match="Invalid record array"):
        RequestInput({"items": records}).record_array("items")


def test_array_budget_is_checked_before_reading_input():
    request = RequestInput({"items": "wrong shape"})
    for method, message in ((request.string_array, "Invalid string array"), (request.record_array, "Invalid record array")):
        with pytest.raises(ValueError, match=message):
            method("items", maximum=-1)
    request = RequestInput({"items": [{"name": "Ada"}], "tags": ["one"]})
    assert request.record_array("items", maximum=1) == [{"name": "Ada"}]
    assert request.string_array("tags", maximum=1) == ["one"]
    with pytest.raises(ValueError, match="Invalid record array"):
        request.record_array("items", maximum=0)
