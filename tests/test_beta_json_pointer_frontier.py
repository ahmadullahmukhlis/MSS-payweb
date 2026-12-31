import pytest
from pyweb import json_serialization as js


def test_pointer_walk_checks_frontier_before_expansion(monkeypatch):
    def unexpected(*args):
        raise AssertionError("Oversized children must not be materialized")

    monkeypatch.setattr(js, "pointer_children", unexpected)
    with pytest.raises(ValueError, match="JSON node budget exceeded"):
        list(js.pointer_walk([1, 2, 3], maximum=2))


def test_pointer_walk_preserves_depth_first_order():
    assert list(js.pointer_walk({"a": [1, 2], "b": 3}, maximum=5)) == [
        "", "/a", "/a/0", "/a/1", "/b"
    ]
