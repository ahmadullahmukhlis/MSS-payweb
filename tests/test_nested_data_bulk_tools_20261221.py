import pytest

from pyweb import nested_data as data


def test_has_all_paths():
    assert data.has_all_paths({"a": None, "b": 0}, ["a", "b"])
    assert not data.has_all_paths({"a": None}, ["a", "b"])


def test_has_any_paths():
    assert data.has_any_paths({"a": None}, ["missing", "a"])
    assert not data.has_any_paths({}, [])


def test_missing_paths():
    assert data.missing_paths({"a": None}, ["b", "a", "c", "b"]) == ["b", "c"]


def test_get_many_paths():
    original = {"a": {"b": [1]}}
    selected = data.get_many_paths(original, ["a.b", "c"], [])
    selected["a.b"].append(2)
    assert original == {"a": {"b": [1]}}
    assert selected["c"] == []


def test_set_many_paths():
    original = {"a": 1}
    assert data.set_many_paths(original, {"b.c": 2, "a": 3}) == {"a": 3, "b": {"c": 2}}
    with pytest.raises(ValueError):
        data.set_many_paths(original, {"b": 2, "a.x": 1})
    assert original == {"a": 1}


def test_replace_path():
    assert data.replace_path({"a": None}, "a", 3) == {"a": 3}
    with pytest.raises(KeyError):
        data.replace_path({}, "a", 3)


def test_transform_path():
    original = {"a": [1]}
    assert data.transform_path(original, "a", lambda value: value + [2]) == {"a": [1, 2]}
    assert original == {"a": [1]}
    with pytest.raises(KeyError):
        data.transform_path({}, "a", str)


def test_copy_path():
    original = {"a": [1]}
    copied = data.copy_path(original, "a", "b")
    copied["b"].append(2)
    assert copied["a"] == [1]
    with pytest.raises(ValueError):
        data.copy_path(original, "a", "a")


def test_swap_paths():
    assert data.swap_paths({"a": 1, "b": None}, "a", "b") == {"a": None, "b": 1}
    with pytest.raises(ValueError):
        data.swap_paths({"a": {"b": 1}}, "a", "a.b")


def test_append_path():
    assert data.append_path({"a": [1]}, "a", 2) == {"a": [1, 2]}
    with pytest.raises(TypeError):
        data.append_path({"a": None}, "a", 2)
