import random
import pytest
from pyweb.collections import Collection, LazyCollection, collect


def test_stable_ranked_records():
    values = [{"id":"a","score":3}, {"id":"b","score":1},
              {"id":"c","score":3}, {"id":"d","score":2}]
    c = collect(values)
    assert c.top_k(2, key="score").pluck("id").all() == ["a","c"]
    assert c.bottom_k(3, key="score").pluck("id").all() == ["b","d","a"]
    assert c.all() == values


def test_lazy_and_callable_keys():
    c = LazyCollection(iter([{"nested":{"n":3}}, {"nested":{"n":1}}]))
    assert c.top_k(1, key="nested.n").all() == [{"nested":{"n":3}}]
    assert collect(["a","xyz","bc"]).bottom_k(2, key=len).all() == ["a","bc"]


def test_ties_and_zero_no_consumption():
    c = LazyCollection(iter([1,2,3]))
    assert c.top_k(0).all() == []
    assert c.bottom_k(10).all() == [1,2,3]
    assert collect([3,3,3]).top_k(2).all() == [3,3]


@pytest.mark.parametrize("items", [[1, "x"], [float("nan")], [True], [None]])
def test_invalid_keys(items):
    with pytest.raises(ValueError):
        collect(items).top_k(1)


def test_budget_and_count():
    with pytest.raises(ValueError, match="budget"):
        LazyCollection(iter(range(10))).top_k(2, max_items=5)
    with pytest.raises(ValueError):
        collect([1]).bottom_k(-1)


def test_reservoir():
    values = list(range(100))
    a = LazyCollection(iter(values)).reservoir_sample(10, rng=random.Random(7)).all()
    b = collect(values).reservoir_sample(10, rng=random.Random(7)).all()
    assert a == b == sorted(set(a))
    assert len(a) == 10
    assert collect([1,2]).reservoir_sample(10).all() == [1,2]
    with pytest.raises(ValueError, match="budget"):
        LazyCollection(iter(range(10))).reservoir_sample(2, max_items=5)
