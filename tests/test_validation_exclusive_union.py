import pytest
from pyweb.validation import Validator, ValidationError

def test_exclusive_union():
    integer = Validator({"value":"required|integer"}, reject_unknown=True)
    string = Validator({"value":"required|string"}, reject_unknown=True)
    assert integer.validate_exclusive_union({"value":3},string) == {"value":3}
    assert integer.validate_exclusive_union({"value":"x"},string) == {"value":"x"}
    with pytest.raises(ValidationError):
        integer.validate_exclusive_union({"value":True},string)
    with pytest.raises(ValidationError) as error:
        integer.validate_exclusive_union({"value":3},integer)
    assert "Multiple" in error.value.errors["_payload"][0]

def test_empty_result_is_valid_match():
    empty = Validator({})
    required = Validator({"value":"required|integer"})
    assert empty.validate_exclusive_union({},required) == {}
