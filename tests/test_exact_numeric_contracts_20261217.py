import pytest
from pyweb import validation_numeric as m
from decimal import Decimal

def test_nonzero():
    assert not m.nonzero("0.00")

def test_nonpositive():
    assert m.nonpositive("-1")

def test_at_least():
    assert m.at_least("1.0",1)

def test_at_most():
    assert not m.at_most("2",1)

def test_exclusive_interval():
    assert not m.exclusive_interval("1",1,3)

def test_within_tolerance():
    assert m.within_tolerance("1.01","1","0.01")

def test_step_from():
    assert m.step_from("1.3","0.1","0.2")

def test_significant_digits():
    assert not m.significant_digits("1.230",3)

def test_integer_between():
    assert not m.integer_between("2.5",1,3)

def test_exact_scale():
    assert m.exact_scale("1.20",2)
