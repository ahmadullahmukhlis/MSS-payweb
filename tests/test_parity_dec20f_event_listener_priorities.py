import pytest
from pyweb.event_listener_priorities import PriorityEvents,register_batch

def test_batch_capacity():
    events=PriorityEvents(maximum=1)
    with pytest.raises(ValueError):register_batch(events,[("a",lambda p:None,0,False),("b",lambda p:None,0,False)])
    assert events.inventory("a")==[]
