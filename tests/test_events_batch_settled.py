import pytest
from pyweb.services import Events

def test_batch_continues_after_failure():
    events = Events()
    def fail(value):
        raise ValueError("failed")
    events.listen("first", fail)
    events.listen("first", lambda v: v * 2)
    events.listen("second", lambda v: v + 1)
    first, second, empty = events.dispatch_many_settled([("first", 3), ("second", 4), ("empty", None)])
    assert first["results"] == [(1, 6)]
    assert isinstance(first["errors"][0], ValueError)
    assert second == {"event": "second", "results": [(0, 5)], "errors": {}}
    assert empty["results"] == []

def test_invalid_batch_has_no_side_effect():
    events = Events()
    calls = []
    events.listen("a", calls.append)
    with pytest.raises(ValueError):
        events.dispatch_many_settled([("a", 1), ("", 2)])
    assert calls == []
