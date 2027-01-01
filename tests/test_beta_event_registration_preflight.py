import pytest
from pyweb.services import Events


def lazy(payload):
    yield payload


class AsyncListener:
    async def __call__(self, payload):
        return payload


@pytest.mark.parametrize("listener", [lazy, AsyncListener()])
def test_invalid_listener_never_partially_registers(listener):
    events = Events()
    with pytest.raises(ValueError):
        events.listen("event", listener)
    with pytest.raises(ValueError):
        events.listen_many("event", [lambda value: value, listener])
    with pytest.raises(ValueError):
        events.listen_once("event", listener)
    with pytest.raises(TypeError):
        events.listen_when("event", lambda value: True, listener)
    with pytest.raises(TypeError):
        with events.subscribe("event", listener):
            pass
    assert events.listener_count("event") == 0
