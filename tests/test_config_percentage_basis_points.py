from decimal import Decimal
from fractions import Fraction
import pytest
from pyweb.config_percentage_basis_points import *

def test_parse():
    assert percentage("12.50%")==Decimal("12.50")
    with pytest.raises(ValueError): percentage(12.5)
def test_basis(): assert basis_points("1.25")==125
def test_from_basis():
    assert from_basis_points(125)==Decimal("1.25")
    with pytest.raises(ValueError): from_basis_points(True)
def test_ratio(): assert percentage_ratio("12.50")==Fraction(1,8)
def test_complement(): assert complement("12.50")==Decimal("87.50")
def test_amount(): assert percentage_of(3,"50")==Fraction(3,2)
def test_between(): assert percentage_between(30,20,40)
def test_sum():
    assert percentage_sum([25,75])==100
    with pytest.raises(ValueError): percentage_sum([75,75])
def test_format(): assert format_percentage(5)=="5.00%"
def test_difference(): assert percentage_difference("10.25","11.00")==-75
