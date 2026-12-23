import pytest
from pyweb import collection_multiset_operations as m

def test_bag_validate_counts():
    assert m.bag_validate_counts({'a':2,'b':0})=={'a':2}

def test_bag_count_delta():
    assert m.bag_count_delta({'a':2},{'a':1,'b':2})=={'a':-1,'b':2}

def test_bag_apply_delta():
    assert m.bag_apply_delta({'a':2},{'a':-2,'b':1})=={'b':1}

def test_bag_transfer():
    assert m.bag_transfer({'a':3},{},{'a':2})==({'a':1},{'a':2})

def test_bag_counts_merge():
    assert m.bag_counts_merge({'a':2},{'a':3})=={'a':5}

def test_bag_reserve():
    with pytest.raises(ValueError):m.bag_reserve({'a':1},{'a':2})

def test_bag_capacity():
    assert m.bag_capacity({'a':5,'b':7},{'a':2,'b':3})==2

def test_bag_fulfillment():
    assert m.bag_fulfillment({'a':1},{'a':2})['unfilled']=={'a':1}

def test_bag_weighted_total():
    from decimal import Decimal
    assert m.bag_weighted_total({'a':3},{'a':'0.1'})==Decimal('0.3')

def test_bag_compare_exchange():
    assert m.bag_compare_exchange({'a':1},{'a':1},{'a':1})=={'a':2}
