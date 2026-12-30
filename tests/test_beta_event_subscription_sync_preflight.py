import pytest
from pyweb.services import Events


def test_temporary_subscription_requires_synchronous_listener():
    events=Events()
    async def asynchronous(payload):
        return payload
    async def generator(payload):
        yield payload
    for invalid in (None,asynchronous,generator):
        with pytest.raises(TypeError,match="Expected synchronous listener"):
            with events.subscribe("event",invalid):
                pytest.fail("invalid subscription entered")
        assert events.listener_count("event")==0
    with events.subscribe("event",lambda value:value+1):
        assert events.dispatch("event",3)==[4]
    assert events.listener_count("event")==0
