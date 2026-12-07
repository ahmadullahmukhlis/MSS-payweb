import pytest
from pyweb.billing_allocation_minor import allocate

def test_exact():
    assert allocate(100,{"b":1,"a":1,"c":1})=={"a":34,"b":33,"c":33}
    assert sum(allocate(-101,{"a":3,"b":2}).values())==-101
    assert allocate(5,{"a":0,"b":1})=={"a":0,"b":5}
    with pytest.raises(ValueError): allocate(1,{"a":0})
