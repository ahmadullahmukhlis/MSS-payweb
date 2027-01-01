import pytest
from pyweb.services import Events


def test_dispatch_many_required():
    events = Events()
    seen = []
    events.listen("a", seen.append)
    with pytest.raises(LookupError):
        events.dispatch_many_required([("a", 1), ("missing", 2)])
    assert seen == []
    events.listen("b", seen.append)
    assert events.dispatch_many_required([("a", 1), ("b", 2)]) == ([None], [None])
    assert seen == [1, 2]
