import pytest
from pyweb.request_input import RequestInput


@pytest.mark.parametrize("name", ["required_array","integer_array","boolean_array","number_array","uuid_array"])
def test_invalid_array_budget_precedes_missing_input(name):
    method=getattr(RequestInput({}),name)
    for maximum in (-1, True, 1001):
        with pytest.raises(ValueError):
            method("items",maximum=maximum)
    with pytest.raises(KeyError):
        method("items",maximum=1)


def test_typed_arrays_keep_strict_types_and_empty_semantics():
    request=RequestInput({"ints":[1,2],"bools":[True,False],"empty":[]})
    assert request.integer_array("ints",maximum=2)==[1,2]
    assert request.boolean_array("bools",maximum=2)==[True,False]
    assert request.required_array("empty",maximum=0)==[]
    with pytest.raises(ValueError):
        request.integer_array("bools")
    with pytest.raises(ValueError):
        request.boolean_array("ints")
