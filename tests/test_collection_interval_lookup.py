import pytest
from pyweb.collection_interval_lookup import IntervalLookup
def idx(): return IntervalLookup([(5,8,"b"),(0,3,"a")])
def test_size():
    assert idx().size()==2
    with pytest.raises(ValueError): IntervalLookup([(0,3,1),(2,4,2)])
def test_intervals(): assert idx().intervals()==((0,3,"a"),(5,8,"b"))
def test_locate(): assert idx().locate(5)==(5,8,"b") and idx().locate(8) is None
def test_contains(): assert idx().contains(0) and not idx().contains(3)
def test_get(): assert idx().get(4,"missing")=="missing" and idx().get(1)=="a"
def test_intersecting():
    assert idx().intersecting(3,5)==()
    assert idx().intersecting(2,6)==idx().intervals()
def test_coverage(): assert idx().coverage(2,6)==2
def test_gaps():
    assert idx().gaps(-1,9)==((-1,0),(3,5),(8,9))
    assert idx().gaps(4,4)==()
def test_total(): assert idx().total_coverage()==6
def test_bounds(): assert idx().bounds()==(0,8) and IntervalLookup([]).bounds() is None
