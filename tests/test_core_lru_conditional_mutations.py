import pytest
from concurrent.futures import ThreadPoolExecutor
from pyweb.cache_bounded_lru import BoundedLRU


def test_compare_and_swap():
    c = BoundedLRU(2)
    c.put("a", 1)
    assert not c.compare_and_swap("a", True, 2)
    assert c.compare_and_swap("a", 1, 2)
    assert c.peek("a") == 2


def test_compare_and_delete():
    c = BoundedLRU(2)
    c.put("a", None)
    assert c.compare_and_delete("a", None)
    assert not c.compare_and_delete("a", None)


def test_increment_atomic():
    c = BoundedLRU(1)
    c.put("old", 1)
    assert c.increment("n") == (1, ("old", 1))
    with ThreadPoolExecutor(max_workers=4) as executor:
        list(executor.map(lambda _: c.increment("n"), range(100)))
    assert c.peek("n") == 101
    with pytest.raises(TypeError):
        c.increment("n", True)


def test_evict_oldest():
    c = BoundedLRU(3)
    c.put("a", 1)
    c.put("b", 2)
    assert c.evict_oldest(5) == (("a", 1), ("b", 2))


def test_touch_many():
    c = BoundedLRU(3)
    c.put("a", 1)
    c.put("b", 2)
    assert c.touch_many(["a", "missing"]) == ("a",)
    assert c.keys() == ("b", "a")
