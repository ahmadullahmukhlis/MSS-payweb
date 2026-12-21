import pytest
from pyweb.fluent import Fluent


def test_values_are_detached():
    original = Fluent({"a": [1]})
    original.values()[0].append(2)
    assert original.get("a") == [1]


def test_items_are_detached():
    original = Fluent({"a": {"b": 1}})
    original.items()[0][1]["b"] = 2
    assert original.get("a") == {"b": 1}


def test_count():
    assert Fluent({"a": None}).count() == 1


def test_is_empty():
    assert Fluent().is_empty() and not Fluent({"a": None}).is_empty()


def test_missing_keys():
    assert Fluent({"a": None}).missing_keys("a", "b", "b", "c") == ("b", "c")


def test_require_all():
    source = Fluent({"a": [1]})
    assert source.require_all("a") == {"a": [1]}
    with pytest.raises(KeyError):
        source.require_all("a", "b")


def test_overlay_existing():
    source = Fluent({"a": 1, "b": 2})
    assert source.overlay_existing({"a": 3}).all() == {"a": 3, "b": 2}
    assert source.get("a") == 1
    with pytest.raises(KeyError):
        source.overlay_existing({"c": 4})


def test_without_none():
    assert Fluent({"a": None, "b": False, "c": 0}).without_none().all() == {"b": False, "c": 0}


def test_select_ordered():
    assert Fluent({"a": 1, "b": 2}).select_ordered("b", "x", "a").keys() == ("b", "a")


def test_intersection():
    assert Fluent({"a": 1, "b": 2}).intersection(Fluent({"a": True, "b": 2})).all() == {"b": 2}
