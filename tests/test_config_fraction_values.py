from pyweb.config_fraction_values import *
from fractions import Fraction
import pytest

def test_case_1():
    assert fraction_value('2/4') == Fraction(1,2)

def test_case_2():
    assert fraction_bounds('1/2',0,1)==Fraction(1,2)

def test_case_3():
    assert fraction_format('2/4')=='1/2'

def test_case_4():
    assert fraction_add('1/2','1/3')==Fraction(5,6)

def test_case_5():
    assert fraction_subtract(1,'1/2')==Fraction(1,2)

def test_case_6():
    assert fraction_multiply('1/2',2)==1

def test_case_7():
    assert fraction_divide(1,2)==Fraction(1,2)

def test_case_8():
    assert fraction_floor('-1/2')==-1

def test_case_9():
    assert fraction_ceil('-1/2')==0

def test_case_10():
    assert fraction_fields({'a':'1/2'})=={'a':Fraction(1,2)}
