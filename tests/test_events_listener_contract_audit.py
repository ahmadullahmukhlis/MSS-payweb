import pytest
from pyweb.services import Events
from pyweb.events_listener_contract_audit import EventContracts
def test_contract():
    bus=Events()
    c=EventContracts(bus,{"order":["billing"]})
    with pytest.raises(RuntimeError):c.require_complete()
    calls=[]
    c.listen("order","billing",calls.append)
    c.require_complete()
    bus.dispatch("order",{"id":1})
    assert calls==[{"id":1}]
