import pytest
from pyweb.inertia_validation_error_bag_adapter import validate_bags, replace_bag, error_bag

@pytest.mark.parametrize("name", [None, 1, "", "__proto__"])
def test_invalid_nested_bag_name(name):
    with pytest.raises(ValueError):
        validate_bags({name: {"email": "Required"}})
    with pytest.raises(ValueError):
        replace_bag({}, name, {"email": "Required"})

def test_flat_and_named_errors_remain_supported():
    errors = {"email": "Required"}
    assert error_bag(errors) == errors
    assert validate_bags({"login": errors}) == {"login": errors}
    assert replace_bag({}, "login", errors) == {"login": errors}
