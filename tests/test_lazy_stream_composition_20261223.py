from itertools import count

import pytest

from pyweb.collections import LazyCollection


def test_drop_last():
    assert LazyCollection(count()).drop_last(2).take(3).all() == [0, 1, 2]


def test_take_last():
    assert LazyCollection(range(5)).take_last(2).all() == [3, 4]


def test_distinct_consecutive():
    assert LazyCollection([1, 1, 2, 1]).distinct_consecutive().all() == [1, 2, 1]


def test_interleave():
    assert LazyCollection([1, 2, 3]).interleave([4], [5, 6]).all() == [1, 4, 5, 2, 6, 3]


def test_merge_sorted():
    assert LazyCollection([1, 4]).merge_sorted([2, 3]).all() == [1, 2, 3, 4]


def test_repeat_each():
    assert LazyCollection(count()).repeat_each(2).take(5).all() == [0, 0, 1, 1, 2]


def test_step_between():
    assert LazyCollection([1, 3, 5]).step_between(lambda a, b: (a+b)//2).all() == [1, 2, 3, 4, 5]


def test_batch_exact():
    batches = LazyCollection([1, 2, 3]).batch_exact(2)
    assert batches.first().all() == [1, 2]
    with pytest.raises(ValueError):
        batches.all()


def test_running_extrema():
    assert LazyCollection([3, 1, 5]).running_extrema().all() == [(3, 3), (1, 3), (1, 5)]


def test_consume():
    stream = LazyCollection(count())
    assert stream.consume(3) == 3
    assert stream.first() == 3
