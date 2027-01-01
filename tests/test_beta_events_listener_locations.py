import pytest
from pyweb.services import Events

def test_events_for_listener():
    events = Events()
    a = lambda payload: None
    b = lambda payload: None
    events.listen("first", a)
    events.listen("second", b)
    events.listen("third", a)
    assert events.events_for_listener(a) == ("first", "third")
    assert events.events_for_listener(b) == ("second",)
    assert events.events_for_listener(lambda payload: None) == ()
    with pytest.raises(TypeError):
        events.events_for_listener(None)
