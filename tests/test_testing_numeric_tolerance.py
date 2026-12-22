from pyweb.testing_numeric_tolerance import *

def test_assert_close():
    assert assert_close(1.001,1,0,0.01) == None


def test_assert_between():
    assert assert_between(2,1,3) == None


def test_assert_finite():
    assert assert_finite([1,2]) == None


def test_assert_monotonic():
    assert assert_monotonic([1,2,2]) == None


def test_assert_nonincreasing():
    assert assert_nonincreasing([3,2,2]) == None


def test_assert_vector_close():
    assert assert_vector_close([1,2],[1,2]) == None


def test_assert_sum_close():
    assert assert_sum_close([0.1,0.2],0.3) == None


def test_assert_probability():
    assert assert_probability(0.5) == None


def test_assert_probability_distribution():
    assert assert_probability_distribution([0.25,0.75]) == None


def test_assert_percentage():
    assert assert_percentage(75) == None
