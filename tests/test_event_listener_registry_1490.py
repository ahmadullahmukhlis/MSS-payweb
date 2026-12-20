import pytest
from pyweb.event_listener_registry import ListenerRegistry
def test_registry():
    r=ListenerRegistry()
    a=lambda x:x+1
    b=lambda x:x*2
    r.add("x",a)
    r.add("x",b,priority=5)
    assert r.listeners("x")== (b,a)
    assert r.dispatch("x",3)==(6,4)
    with pytest.raises(ValueError): r.add("x",a)
    assert r.remove("x",a)
    assert not r.remove("x",a)
    assert r.dispatch("missing",3)==()
