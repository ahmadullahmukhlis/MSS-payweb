import pytest
from pyweb.services import Events
from pyweb.events_listener_outcome_observer import listen_observed
def test_observer():
    events=Events()
    records=[]
    def fail(payload):raise ValueError("example")
    listen_observed(events,"created",fail,records.append,clock=lambda:1)
    with pytest.raises(ValueError):events.dispatch("created",{})
    assert records==[{"event":"created","outcome":"failed","seconds":0}]
