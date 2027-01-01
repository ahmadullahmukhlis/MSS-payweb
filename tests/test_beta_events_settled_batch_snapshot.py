import pytest
from pyweb.services import Events


def test_settled_batch_snapshot():
    events = Events()
    seen = []
    items = [("first", 1), ("second", 2)]
    def first(payload):
        seen.append(payload)
        items.clear()
    events.listen("first", first)
    events.listen("second", seen.append)
    result = events.dispatch_many_settled(items)
    assert seen == [1, 2]
    assert tuple(entry["event"] for entry in result) == ("first", "second")
