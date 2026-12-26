import pytest
from fractions import Fraction
from pyweb.collection_prefix_index import PrefixIndex

def test_total(): assert PrefixIndex([1,2,3]).total()==6
def test_sum(): assert PrefixIndex([1,2,3]).sum(1,3)==5
def test_average(): assert PrefixIndex([1,2]).average(0,2)==Fraction(3,2)
def test_before(): assert PrefixIndex([1,2]).before(1)==1
def test_after(): assert PrefixIndex([1,2]).after(1)==2
def test_value(): assert PrefixIndex([1,2]).value(1)==2
def test_windows(): assert PrefixIndex([1,2,3]).windows(2)==(3,5)
def test_first(): assert PrefixIndex([1,2]).first_at_least(2)==2
def test_last():
    assert PrefixIndex([1,0,2]).last_at_most(1)==2
    with pytest.raises(ValueError): PrefixIndex([-1]).last_at_most(1)
def test_partition():
    assert PrefixIndex([1,2,3]).partition([1,2])==(1,2,3)
    with pytest.raises(ValueError): PrefixIndex([1,2]).partition([2,1])
