import pytest
from fractions import Fraction
from pyweb.collection_prefix_totals import PrefixTotals
def p(): return PrefixTotals([2,0,3,5])
def test_size(): assert p().size()==4
def test_values():
    assert p().values()==(2,0,3,5)
    with pytest.raises(ValueError): PrefixTotals([-1])
def test_total(): assert p().total()==10
def test_prefix():
    assert p().prefix(3)==5
    with pytest.raises(IndexError): p().prefix(-1)
def test_range():
    assert p().range_total(1,3)==3
    with pytest.raises(ValueError): p().range_total(3,1)
def test_suffix(): assert p().suffix(3)==5
def test_mean():
    assert p().range_mean(1,3)==Fraction(3,2)
    with pytest.raises(ValueError): p().range_mean(1,1)
def test_lower():
    assert p().lower_bound(2)==1
    assert p().lower_bound(11) is None
def test_windows(): assert p().windows(2)==(2,3,8)
def test_share():
    assert p().share(0,1)==Fraction(1,5)
    with pytest.raises(ValueError): PrefixTotals([0]).share(0,1)
