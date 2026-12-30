import pytest
from pyweb.services import Events


def test_async_generator_listeners_are_rejected_without_partial_registration():
    events=Events()
    async def generator(payload):yield payload
    with pytest.raises(ValueError):
        events.listen("test",generator)
    with pytest.raises(ValueError):
        events.listen_once("test",generator)
    with pytest.raises(ValueError):
        events.listen_many("test",[lambda payload:payload,generator])
    assert events.listener_count("test")==0
    events.listen_many("test",[lambda payload:payload,lambda payload:payload+1])
    assert events.dispatch("test",3)==[3,4]
