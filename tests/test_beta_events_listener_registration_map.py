import pytest
from pyweb.services import Events

def test_listen_mapping():
    events = Events()
    callback = lambda payload: payload
    with pytest.raises(ValueError):
        events.listen_mapping([("a", callback), ("b", None)])
    assert events.listeners("a") == ()
    assert events.listen_mapping([("a", callback), ("b", callback)]) == 2
    assert events.listeners("a") == (callback,)
    assert events.listeners("b") == (callback,)
