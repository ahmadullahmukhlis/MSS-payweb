import pytest
from pyweb.services import Events

@pytest.mark.parametrize("method", ["dispatch", "dispatch_until"])
def test_dispatch_rejects_hidden_awaitable(method):
    events = Events()
    seen = []
    async def result():
        seen.append("unexpected")
    def listener(payload):
        return result()
    events.listen("event", listener)
    events.listen("event", lambda payload: seen.append("later"))
    with pytest.raises(TypeError):
        getattr(events, method)("event")
    assert seen == []

def test_dispatch_until_preserves_false_result():
    events = Events()
    events.listen("event", lambda payload: None)
    events.listen("event", lambda payload: False)
    events.listen("event", lambda payload: pytest.fail("Unexpected listener"))
    assert events.dispatch_until("event") is False

def test_dispatch_preserves_listener_order_and_payload():
    events = Events()
    events.listen("event", lambda value: value + 1)
    events.listen("event", lambda value: value * 2)
    assert events.dispatch("event", 3) == [4, 6]
