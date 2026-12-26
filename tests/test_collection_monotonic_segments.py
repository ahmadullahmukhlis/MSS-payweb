import pytest
from pyweb.collection_monotonic_segments import *

def test_directions(): assert directions([1,2,2,1])==(1,0,-1)
def test_increasing(): assert is_increasing([1,1,2]) and not is_increasing([1,1],strict=True)
def test_decreasing(): assert is_decreasing([2,1],strict=True)
def test_segments(): assert monotonic_segments([1,3,2])==((0,2,1),(1,3,-1))
def test_values(): assert segment_values([1,3,2])==((1,3),(3,2))
def test_turning(): assert turning_points([1,3,2])==(1,)
def test_longest(): assert longest_segment([1,2,3,2])==(0,3,1)
def test_plateaus(): assert plateau_ranges([1,1,2,2])==((0,2),(2,4))
def test_changes(): assert trend_changes([1,2,1,2])==2
def test_report():
    assert segment_report([])=={"count":0,"segments":(),"turns":(),"plateaus":()}
    with pytest.raises(ValueError): directions([float("nan"),1])
