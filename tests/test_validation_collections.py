import pytest
from pyweb.validation_collections import *

def test_min_items():
    assert min_items([1,2],2)

def test_max_items():
    assert not max_items([1,2],1)

def test_exact_items():
    assert exact_items([],0)

def test_unique_items():
    assert not unique_items([[1],[1]])

def test_all_items():
    assert all_items([2,4],lambda x:x%2==0)

def test_any_item():
    assert any_item([1,2],lambda x:x==2)

def test_none_items():
    assert none_items([1],lambda x:x<0)

def test_required_keys():
    assert required_keys({'x':None},['x'])

def test_allowed_keys():
    assert not allowed_keys({'x':1,'y':2},['x'])

def test_exact_keys():
    assert exact_keys({'x':1},['x'])

def test_distinct_by():
    assert not distinct_by(['a','A'],str.lower)

def test_item_errors():
    assert item_errors([1,2,3],lambda x:x%2==0)==[0,2]
