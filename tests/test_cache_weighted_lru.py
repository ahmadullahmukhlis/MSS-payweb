import pytest
from concurrent.futures import ThreadPoolExecutor
from pyweb.cache_weighted_lru import WeightedLRU


def cache(**options):
    return WeightedLRU(weigh=lambda key, value: len(value), **{"max_weight": 5, "max_items": 3, **options})


def test_weight_eviction():
    c = cache()
    c.put("a", "12")
    c.put("b", "34")
    assert c.put("c", "567") == (("a", "12"),)
    assert c.statistics()["weight"] == 5


def test_item_budget():
    c = cache(max_items=1)
    c.put("a", "1")
    assert c.put("b", "2") == (("a", "1"),)


def test_read_recency_and_peek():
    c = cache(max_items=2)
    c.put_many([("a", "1"), ("b", "2")])
    assert c.get("a") == "1"
    assert c.peek("b") == "2"
    assert c.put("c", "3") == (("b", "2"),)


def test_replacement_updates_weight():
    c = cache()
    c.put("a", "123")
    c.put("a", "1")
    assert c.statistics()["weight"] == 1


def test_overweight_rejected_without_mutation():
    c = cache()
    c.put("a", "1")
    with pytest.raises(ValueError):
        c.put("a", "123456")
    assert c.snapshot() == (("a", "1"),)


def test_batch_preflight():
    c = cache()
    with pytest.raises(ValueError):
        c.put_many([("a", "1"), ("b", "123456")])
    with pytest.raises(ValueError):
        c.put_many([("a", "1"), ("a", "2")])
    assert c.snapshot() == ()


def test_resize():
    c = cache()
    c.put_many([("a", "12"), ("b", "34")])
    assert c.resize(max_weight=2, max_items=1) == (("a", "12"),)
    assert c.statistics()["weight"] == 2


def test_touch_pop_clear():
    c = cache()
    c.put_many([("a", "1"), ("b", "2")])
    assert c.touch("a") and not c.touch("missing")
    assert c.snapshot() == (("b", "2"), ("a", "1"))
    assert c.pop("a") == "1"
    assert c.clear() == 1
    assert c.statistics()["weight"] == 0


def test_stats_and_invalid_weights():
    c = cache()
    assert c.get("missing") is None
    c.put("a", "1")
    assert c.get("a") == "1"
    assert c.statistics()["hits"] == c.statistics()["misses"] == 1
    with pytest.raises(ValueError):
        c.put("b", "")


def test_concurrent_budget():
    c = cache(max_weight=10, max_items=5)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda n: c.put(n, "12"), range(100)))
    assert c.statistics()["items"] == 5
    assert c.statistics()["weight"] == 10
