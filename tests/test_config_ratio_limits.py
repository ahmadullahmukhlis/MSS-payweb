import pytest
from fractions import Fraction
from pyweb.config_ratio_limits import *
def test_value():
    assert ratio_value(2,4)==Fraction(1,2)
    with pytest.raises(ValueError): ratio_value(1,0)
def test_at_most(): assert ratio_at_most(1,2,2,3)
def test_at_least(): assert ratio_at_least(2,3,1,2)
def test_floor(): assert ratio_floor(1,3,10)==3
def test_ceil(): assert ratio_ceil(1,3,10)==4
def test_complement(): assert ratio_complement(1,3)==Fraction(2,3)
def test_basis(): assert ratio_basis_points(1,4)==2500
def test_compare(): assert ratio_compare(1,2,2,4)==0
def test_capacity(): assert ratio_capacity(2,3,9)==6
def test_fields(): assert ratio_fields({"a":(1,2)})=={"a":Fraction(1,2)}
