import pytest
from pyweb.services import Events

def test_forget_under():
    events = Events()
    events.listen("order.a", lambda payload: None)
    events.listen("order.b", lambda payload: None)
    events.listen("user.a", lambda payload: None)
    with pytest.raises(ValueError):
        events.forget_under("order.", maximum=1)
    assert events.listener_count("order.a") == 1
    assert events.forget_under("order.") == {"order.a": 1, "order.b": 1}
    assert events.listener_count("user.a") == 1
