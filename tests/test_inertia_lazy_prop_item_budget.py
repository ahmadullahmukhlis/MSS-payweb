import pytest
from pyweb.inertia_lazy_prop_item_budget import bounded_prop
def test_prop():
    assert bounded_prop(lambda:iter([1,2]),max_items=2).value()==[1,2]
    with pytest.raises(ValueError):bounded_prop(lambda:iter([1,2,3]),max_items=2).value()
