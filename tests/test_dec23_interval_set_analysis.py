import pytest
from pyweb import support_interval_set_algebra as i

def test_interval_capacity():
    items = [(0,3),(2,5),(10,15)]
    assert i.interval_bounds(items) == (0,15)
    assert i.interval_count(items) == 2
    assert i.interval_overlap_measure(items,[(3,12)]) == 4
    assert i.interval_disjoint(items,[(5,10)])
    assert i.interval_shift(items,2) == [(2,7),(12,17)]
    assert i.interval_split(items,3) == ([(0,3)],[(3,5),(10,15)])
    assert i.interval_allocate(items,4) == (0,4)
    assert i.interval_allocate(items,6) is None
    assert i.interval_allocate_many(items,[4,5]) == {"allocated":((0,4),(10,15)),"remaining":((4,5),)}
    assert i.interval_allocate_many(items,[4,6]) is None
    assert i.interval_coverage_ratio(items,0,20) == 0.5
    assert i.interval_longest(items) == (0,5)
    assert i.interval_longest([]) is None
    with pytest.raises(ValueError):
        i.interval_allocate(items,0)
    with pytest.raises(ValueError):
        i.interval_allocate_many(items,[1,2],maximum=1)
