import pytest
from pyweb.billing_capped_allocation import allocate_capped

def test_proportional():
    assert allocate_capped(10,{'a':1,'b':1},{'a':10,'b':10})=={'a':5,'b':5}

def test_cap_redistribution():
    assert allocate_capped(10,{'a':1,'b':1},{'a':2,'b':10})=={'a':2,'b':8}

def test_multiple_caps():
    assert allocate_capped(12,{'a':5,'b':4,'c':1},{'a':2,'b':3,'c':20})=={'a':2,'b':3,'c':7}

def test_zero_weight():
    assert allocate_capped(5,{'a':0,'b':1},{'a':10,'b':5})=={'a':0,'b':5}

def test_zero_total():
    assert allocate_capped(0,{'a':0},{'a':0})=={'a':0}

def test_rounding_tie():
    assert allocate_capped(1,{'b':1,'a':1},{'a':1,'b':1})=={'a':1,'b':0}

def test_capacity_shortfall():
    with pytest.raises(ValueError): allocate_capped(3,{'a':1},{'a':2})

def test_zero_weight_capacity():
    with pytest.raises(ValueError): allocate_capped(3,{'a':0},{'a':3})

def test_mismatched_keys():
    with pytest.raises(ValueError): allocate_capped(1,{'a':1},{'b':1})

def test_boolean_rejected():
    with pytest.raises(ValueError): allocate_capped(True,{'a':1},{'a':1})
