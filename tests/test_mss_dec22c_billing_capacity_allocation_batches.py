from pyweb import billing_capped_allocation as m
import pytest
w={'a':1,'b':1};c={'a':10,'b':10}

def test_allocation_batch():
    assert sum(sum(v.values()) for v in m.allocation_batch([3,4],w,c))==7

def test_allocation_batch_total():
    assert sum(m.allocation_batch_total(m.allocation_batch([3,4],w,c),w,c).values())==7

def test_allocation_batch_report():
    assert sum(m.allocation_batch_report([3,4],w,c)['remaining'].values())==13

def test_allocation_release_plan():
    assert m.allocation_release_plan({'a':2,'b':2},c,{'a':1,'b':0})['released']==1

def test_allocation_transfer():
    assert m.allocation_transfer({'a':2,'b':2},w,c,'a','b',1)=={'a':1,'b':3}

def test_allocation_capacity_reduce():
    assert m.allocation_capacity_reduce({'a':5,'b':5},w,c,{'a':3,'b':10})=={'a':3,'b':7}

def test_allocation_difference():
    assert m.allocation_difference({'a':2,'b':2},{'a':1,'b':3},c)=={'a':-1,'b':1}

def test_allocation_require_conserved():
    assert m.allocation_require_conserved({'a':2,'b':2},{'a':1,'b':3},w,c)=={'a':1,'b':3}

def test_allocation_named_requests():
    assert sum(m.allocation_named_requests({'x':4},w,c)['x'].values())==4

def test_allocation_authorized_requests():
    assert sum(m.allocation_authorized_requests({'x':4},w,c,actor=1,authorize=lambda *v:True)['x'].values())==4

