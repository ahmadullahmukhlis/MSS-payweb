import pytest
from pyweb.collection_sorted_index import SortedIndex
def idx(): return SortedIndex([3,1,2,2,5])
def test_values(): assert idx().values()==(1,2,2,3,5)
def test_lower(): assert idx().lower_bound(2)==1
def test_upper(): assert idx().upper_bound(2)==3
def test_count(): assert idx().count(2)==2
def test_contains(): assert not idx().contains(4)
def test_floor(): assert idx().floor(4)==3 and idx().floor(0) is None
def test_ceiling(): assert idx().ceiling(4)==5 and idx().ceiling(6) is None
def test_between():
    assert idx().between(2,3,include_high=False)==(2,2)
    with pytest.raises(ValueError): idx().between(3,2)
def test_rank(): assert idx().rank(2)==2
def test_kth():
    assert idx().kth(0)==1
    with pytest.raises(IndexError): idx().kth(-1)
