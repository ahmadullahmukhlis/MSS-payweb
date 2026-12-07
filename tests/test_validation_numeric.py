import pytest
from pyweb.validation_numeric import *

def test_number():
    assert number('1.20')==Decimal('1.20')

def test_positive():
    assert positive('0.1')

def test_negative():
    assert negative(-1)

def test_nonnegative():
    assert nonnegative(0)

def test_integral():
    assert integral('2.0')

def test_even():
    assert even(4)

def test_odd():
    assert odd(-3)

def test_multiple_of():
    assert multiple_of('1.5','0.5')

def test_greater_than():
    assert greater_than(3,2)

def test_less_than():
    assert less_than(2,3)

def test_in_interval():
    assert in_interval(2,1,3)

def test_decimal_places():
    assert not decimal_places('1.234',2)
