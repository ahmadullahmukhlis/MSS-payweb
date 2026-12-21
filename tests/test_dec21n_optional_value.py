import pytest
from pyweb.optional_value import OptionalValue as O


def test_or_else_optional():
    assert O().or_else_optional(lambda: O(0)).require() == 0
    assert O(1).or_else_optional(lambda: pytest.fail("called")).require() == 1
    with pytest.raises(TypeError):
        O().or_else_optional(lambda: 1)


def test_tap_empty():
    calls = []
    O().tap_empty(lambda: calls.append(1))
    O(False).tap_empty(lambda: calls.append(2))
    assert calls == [1]


def test_map_if():
    assert O(2).map_if(lambda x: x > 1, lambda x: x * 2).require() == 4
    assert O(0).map_if(bool, lambda x: 2).require() == 0


def test_of_type():
    assert O(True).of_type(int).empty()
    assert O(0).of_type(int).present()


def test_to_tuple():
    assert O(False).to_tuple() == (False,)
    assert O().to_tuple() == ()


def test_to_collection():
    assert O(0).to_collection().all() == [0]
    assert O().to_collection().all() == []


def test_fold():
    assert O(2).fold(3, lambda a, b: a+b) == 5
    assert O().fold(3, lambda a, b: a+b) == 3


def test_from_mapping():
    assert O.from_mapping({"a": False}, "a").present()
    assert O.from_mapping({}, "a").empty()


def test_collect_present():
    assert O.collect_present([O(), O(False), O(0)]) == (False, 0)


def test_exactly_one():
    assert O.exactly_one([O(), O(0)]).require() == 0
    assert O.exactly_one([]).empty()
    with pytest.raises(ValueError):
        O.exactly_one([O(1), O(2)])
