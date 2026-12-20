import pytest
from pyweb.validation_mutually_exclusive_fields import exclusive_fields
def test_exclusive():
    assert exclusive_fields({},["a","b"])
    assert not exclusive_fields({},["a","b"],required=True)
    assert exclusive_fields({"a":0},["a","b"],required=True)
    assert not exclusive_fields({"a":1,"b":2},["a","b"])
    with pytest.raises(ValueError): exclusive_fields({},["a","a"])
