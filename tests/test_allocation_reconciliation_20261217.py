import pytest
from pyweb import billing_allocation_minor as m
from fractions import Fraction

def test_equal_allocation():
    assert m.equal_allocation(5,["a","b"])=={"a":3,"b":2}

def test_basis_point_allocation():
    assert m.basis_point_allocation(100,{"a":2500,"b":7500})=={"a":25,"b":75}

def test_allocation_total():
    assert m.allocation_total({"a":-2,"b":-3})==-5

def test_require_balanced():
    with pytest.raises(ValueError):
        m.require_balanced(5,{"a":4})

def test_allocation_difference():
    assert m.allocation_difference({"a":5},{"a":4,"b":1})=={"a":-1,"b":1}

def test_merge_allocations():
    assert m.merge_allocations({"a":2},{"a":3,"b":1})=={"a":5,"b":1}

def test_allocation_residuals():
    assert sum(m.allocation_residuals(7,{"a":1,"b":2}).values())==0

def test_allocation_report():
    assert m.allocation_report(-9,{"a":1,"b":1})["balanced"]

def test_allocate_with_minimum():
    assert m.allocate_with_minimum(10,{"a":1,"b":3},1)=={"a":3,"b":7}

def test_reverse_allocation():
    assert m.reverse_allocation({"a":2,"b":-1})=={"a":-2,"b":1}
