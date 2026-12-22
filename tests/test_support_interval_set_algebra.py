from pyweb.support_interval_set_algebra import *

def test_interval_union():
    assert interval_union([(1,3)],[(3,5)]) == [(1,5)]


def test_interval_intersection():
    assert interval_intersection([(1,4)],[(3,5)]) == [(3,4)]


def test_interval_difference():
    assert interval_difference([(1,8)],[(3,5)]) == [(1,3),(5,8)]


def test_interval_complement():
    assert interval_complement([(3,5)],1,8) == [(1,3),(5,8)]


def test_interval_symmetric_difference():
    assert interval_symmetric_difference([(1,4)],[(3,5)]) == [(1,3),(4,5)]


def test_interval_measure():
    assert interval_measure([(1,4),(3,5)]) == 4


def test_interval_contains():
    assert interval_contains([(1,4)],4) == False


def test_interval_covers():
    assert interval_covers([(1,4)],[(2,3)]) == True


def test_interval_gaps():
    assert interval_gaps([(1,3),(5,7)]) == [(3,5)]


def test_interval_clip():
    assert interval_clip([(1,8)],3,5) == [(3,5)]
