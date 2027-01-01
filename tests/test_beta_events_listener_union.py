import pytest
from pyweb.services import Events


def test_unique_listeners():
    events = Events()
    a = lambda payload: None
    b = lambda payload: None
    events.listen("first", a)
    events.listen("second", a)
    events.listen("second", b)
    assert events.unique_listeners(["second", "first"]) == (a, b)
    assert events.unique_listeners(["unknown"]) == ()
    assert events.unique_listeners([]) == ()
    with pytest.raises(ValueError):
        events.unique_listeners(["first", "first"])
