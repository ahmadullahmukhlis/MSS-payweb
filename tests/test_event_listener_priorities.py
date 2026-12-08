from pyweb.event_listener_priorities import PriorityEvents

def test_priority():
    events=PriorityEvents()
    token=events.listen("x",lambda p:"low")
    events.listen("x",lambda p:"high",priority=10,once=True)
    assert events.dispatch("x")==["high","low"]
    assert events.dispatch("x")==["low"]
    assert events.remove(token)
    assert events.dispatch("x")==[]
