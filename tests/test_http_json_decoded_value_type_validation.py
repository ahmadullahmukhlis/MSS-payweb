import pytest
from pyweb.http_json_body_strict import validate_decoded_json

@pytest.mark.parametrize("value",[{1:"x"},{"a":float("inf")},{"a":float("nan")},{"a":(1,2)},{"a":b"data"},{"a":object()}])
def test_non_json_values(value):
    with pytest.raises(ValueError):
        validate_decoded_json(value)

def test_nested_valid_document():
    value={"a":[1,True,None,1.5,{"x":"سلام"}]}
    assert validate_decoded_json(value) is value
