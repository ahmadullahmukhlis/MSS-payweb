import pytest
from pyweb.services import Events

def test_listener_counts_under():
    events = Events()
    events.listen("order.created", lambda payload: None)
    events.listen("order.created", lambda payload: None)
    events.listen("order.paid", lambda payload: None)
    events.listen("user.created", lambda payload: None)
    assert events.listener_counts_under("order.") == {"order.created": 2, "order.paid": 1}
    assert events.listener_counts_under("missing.") == {}
    with pytest.raises(ValueError):
        events.listener_counts_under("")
