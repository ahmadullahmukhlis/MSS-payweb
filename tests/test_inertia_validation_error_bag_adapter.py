import pytest
from pyweb.inertia_validation_error_bag_adapter import error_bag
def test_bag():
    assert error_bag({"email":"Required"},name="profile")=={"profile":{"email":"Required"}}
    with pytest.raises(ValueError):error_bag({"constructor.x":"bad"})
    with pytest.raises(ValueError):error_bag({},name="__proto__")
