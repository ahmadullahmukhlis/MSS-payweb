import pytest
from fractions import Fraction
from pyweb.config_size_rate import *
def test_parse():
    assert byte_rate("1B/3s")==Fraction(1,3)
    with pytest.raises(ValueError): byte_rate("1B/0s")
def test_bounds(): assert rate_bounds("2B/1s",1,3)==2
def test_capacity(): assert rate_capacity("1B/3s",2)==Fraction(2,3)
def test_whole(): assert rate_whole_capacity("1B/3s",2)==0
def test_eta(): assert rate_eta("2B/3s",3)==5
def test_compare(): assert rate_compare(1,2)==-1
def test_ratio(): assert rate_ratio(1,2)==Fraction(1,2)
def test_sum(): assert rate_sum([1,"1B/2s"])==Fraction(3,2)
def test_min(): assert rate_minimum([2,"1B/2s"])==Fraction(1,2)
def test_admits(): assert not rate_admits("1B/2s",1,1)
