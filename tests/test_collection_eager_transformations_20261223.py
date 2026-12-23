from random import Random

import pytest

from pyweb.collections import collect


def test_map_into():
    assert collect(["1", "2"]).map_into(int).all() == [1, 2]


def test_collapse():
    assert collect([[1, [2]], (3,), "ab"]).collapse().all() == [1, [2], 3, "ab"]


def test_flatten_and_cycle():
    assert collect([[1, [2]], {"a": 3}]).flatten().all() == [1, 2, {"a": 3}]
    assert collect([[1]]).flatten(0).all() == [[1]]
    cyclic = []
    cyclic.append(cyclic)
    with pytest.raises(ValueError):
        collect([cyclic]).flatten()


def test_ensure():
    items = collect([1, "2"])
    assert items.ensure(int, str) is items
    with pytest.raises(TypeError):
        items.ensure(int)


def test_count_where():
    assert collect(range(5)).count_where(lambda n: n % 2) == 2


def test_percentage():
    assert collect(range(5)).percentage(lambda n: n % 2) == 40
    assert collect().percentage(bool) is None


def test_random_sample():
    items = collect(range(10))
    assert items.random_sample(3, rng=Random(1)).all() == Random(1).sample(range(10), 3)
    with pytest.raises(ValueError):
        items.random_sample(11)


def test_shuffled():
    items = collect(range(5))
    assert sorted(items.shuffled(rng=Random(1))) == items.all()
    assert items.all() == list(range(5))


def test_sort_by_many():
    rows = collect([{"a": 2, "b": 1}, {"a": 1, "b": 0}, {"a": 1, "b": 2}])
    assert rows.sort_by_many(("a", False), ("b", True)).pluck("b").all() == [2, 0, 1]


def test_last_index_where():
    assert collect([1, 2, 1]).last_index_where(lambda n: n == 1) == 2
    assert collect().last_index_where(bool, -1) == -1
