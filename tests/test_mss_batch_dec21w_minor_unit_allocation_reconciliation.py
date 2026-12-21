from pyweb import billing_allocation_minor as m
from fractions import Fraction
import pytest
p={'a':3,'b':7}

def test_allocation_sign_consistent():
    assert m.allocation_sign_consistent(p) and not m.allocation_sign_consistent({'a':2,'b':-1})

def test_allocation_require_sign():
    assert m.allocation_require_sign(p)==p

def test_allocation_share():
    assert m.allocation_share(p,'a')==Fraction(3,10)

def test_allocation_nonzero():
    assert m.allocation_nonzero({'a':0,'b':1})=={'b':1}

def test_allocation_minimum():
    assert m.allocation_minimum(p)==3

def test_allocation_maximum():
    assert m.allocation_maximum(p)==7

def test_allocation_require_bounds():
    assert m.allocation_require_bounds(p,{'a':(2,4)})==p

def test_allocation_transfer():
    assert m.allocation_transfer(p,'b','a',2)=={'a':5,'b':5}

def test_allocation_group_totals():
    assert m.allocation_group_totals(p,{'a':'x','b':'x'})=={'x':10}

def test_allocation_reconciliation():
    assert m.allocation_reconciliation(p,p)['balanced']

