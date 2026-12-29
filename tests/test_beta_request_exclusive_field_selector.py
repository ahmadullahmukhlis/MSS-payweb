import pytest
from pyweb.request_input import RequestInput


def test_exclusive_input_selectors_validate_before_lookup():
    request=RequestInput({"name":"Ada"})
    for keys in ((), ("name",[]), ("name",""), ("name",)*1001):
        with pytest.raises(ValueError,match="Invalid field group"):
            request.exactly_one_of(*keys)
    assert request.exactly_one_of("name","other")==("name","Ada")
    assert request.exactly_one_of("name","name")==("name","Ada")
    with pytest.raises(ValueError,match="Expected exactly one field"):
        RequestInput({"a":1,"b":2}).exactly_one_of("a","b")
    for keys in (("name",[]), ("name",""), ("name",)*1001):
        with pytest.raises(ValueError):
            request.reject_unknown(*keys)
    assert request.reject_unknown("name") is request
    assert RequestInput({}).reject_unknown().all()=={}
