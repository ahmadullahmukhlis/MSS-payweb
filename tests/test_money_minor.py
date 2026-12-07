import pytest
from pyweb.money_minor import *

def test_to_minor():
    assert to_minor('1.235')==124

def test_from_minor():
    assert from_minor(123)==Decimal('1.23')

def test_add_minor():
    assert add_minor(1,2,3)==6

def test_subtract_minor():
    assert subtract_minor(5,2)==3

def test_multiply_minor():
    assert multiply_minor(100,'1.2')==120

def test_percentage_minor():
    assert percentage_minor(1000,15)==150

def test_split_minor():
    assert split_minor(-10,3)==[-4,-3,-3]

def test_allocate_minor():
    assert allocate_minor(10,[1,2])==[3,7]

def test_discount_minor():
    assert discount_minor(100,10)==90

def test_tax_minor():
    assert tax_minor(100,10)==10

def test_inclusive_tax_minor():
    assert inclusive_tax_minor(110,10)==10

def test_format_minor():
    assert format_minor(123,'usd')=='USD 1.23'
