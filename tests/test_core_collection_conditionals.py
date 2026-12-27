import pytest
from pyweb.collections import collect


def test_when_empty():
    assert collect().when_empty(lambda c: c.append(1)).all() == [1]
    assert collect([2]).when_empty(lambda c: c.append(1)).all() == [2]


def test_when_not_empty():
    assert collect([2]).when_not_empty(lambda c: c.append(1)).all() == [2, 1]
    assert collect().when_not_empty(lambda c: c.append(1)).all() == []


def test_unless_empty():
    assert collect([2]).unless_empty(lambda c: c.append(1)).all() == [2, 1]


def test_unless_not_empty():
    assert collect().unless_not_empty(lambda c: c.append(1)).all() == [1]


def test_pipe_through():
    assert collect([1, 2]).pipe_through([lambda c: c.map(lambda x: x * 2), lambda c: c.sum()]) == 6
    with pytest.raises(ValueError):
        collect().pipe_through([None])
