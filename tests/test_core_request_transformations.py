import pytest
from pyweb.request_input import RequestInput


def test_merge_isolated():
    source = RequestInput({"a": [1], "b": 2})
    incoming = {"a": [3]}
    result = source.merge(incoming)
    incoming["a"].append(4)
    assert result.all() == {"a": [3], "b": 2}
    assert source.all() == {"a": [1], "b": 2}


def test_merge_if_missing_preserves_null():
    assert RequestInput({"a": None}).merge_if_missing({"a": 1, "b": 2}).all() == {"a": None, "b": 2}


def test_replace():
    source = RequestInput({"a": 1})
    assert source.replace({"b": 2}).all() == {"b": 2}
    assert source.all() == {"a": 1}


def test_when_filled():
    source = RequestInput({"a": [1], "b": " ", "c": False})
    assert source.when_filled("a", lambda value: value + [2]) == [1, 2]
    assert source.when_filled("b", lambda value: None) is source
    assert source.when_filled("c", lambda value: value) is False


def test_when_missing():
    source = RequestInput({"a": None})
    assert source.when_missing("b", lambda value: "missing") == "missing"
    assert source.when_missing("a", lambda value: "missing", lambda value: "present") == "present"
    async def callback(value):
        return value
    with pytest.raises(TypeError, match="synchronous"):
        source.when_missing("b", callback)
