import pytest
from pyweb.services import Events

def test_invalid_listener_registration():
    events=Events()
    async def listener(payload):return payload
    for name,fn in (("",lambda p:p),("event",None),("event",listener)):
        with pytest.raises(ValueError):events.listen(name,fn)
    assert events.dispatch("event",1)==[]
    events.listen("event",lambda p:p+1)
    assert events.dispatch("event",1)==[2]
