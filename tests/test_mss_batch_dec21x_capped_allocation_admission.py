from pyweb import billing_capped_allocation as m
import pytest
w={'a':1,'b':2}
c={'a':4,'b':8}

def test_weighted_capacity():
    assert m.weighted_capacity(w,c)==12

def test_capacity_remaining():
    assert m.capacity_remaining({'a':2,'b':3},c)=={'a':2,'b':5}

def test_capacity_saturated():
    assert m.capacity_saturated(c,c)==('a','b')

def test_capacity_can_allocate():
    assert not m.capacity_can_allocate(13,w,c)

def test_capacity_shortfall():
    assert m.capacity_shortfall(15,w,c)==3

def test_capacity_plan():
    assert m.capacity_plan(12,w,c)['remaining']=={'a':0,'b':0}

def test_capacity_utilization():
    assert m.capacity_utilization({'a':2,'b':4},c)=={'a':0.5,'b':0.5}

def test_capacity_require_allocation():
    assert m.capacity_require_allocation(12,c,w,c)==c

def test_capacity_allocate_increment():
    assert m.capacity_allocate_increment(3,{'a':1,'b':2},w,c)=={'a':2,'b':4}

def test_capacity_release():
    assert m.capacity_release(c,c,{'a':2})=={'a':2,'b':8}
