import pytest
from pyweb.event_listener_priorities import PriorityEvents

def fail(_):
    raise ValueError("failed")

def test_failure_preserves_unreached_once():
    e=PriorityEvents()
    bad=e.listen("event",fail,priority=10)
    later=e.listen("event",lambda _:42,once=True)
    with pytest.raises(ValueError):e.dispatch("event")
    assert e.has_token(later)
    e.remove(bad)
    assert e.dispatch("event")==[42]
    assert not e.has_token(later)

def test_once_failure_consumes_only_attempted():
    e=PriorityEvents()
    token=e.listen("event",fail,once=True)
    with pytest.raises(ValueError):e.dispatch("event")
    assert not e.has_token(token)

def test_recursive_once():
    e=PriorityEvents()
    e.listen("event",lambda _:e.dispatch("event"),once=True)
    assert e.dispatch("event")==[[]]

@pytest.mark.parametrize("method",["dispatch","dispatch_settled","dispatch_until"])
def test_removed_listener_skipped(method):
    e=PriorityEvents()
    def remove(_):
        e.remove(token)
    e.listen("event",remove,priority=10)
    token=e.listen("event",lambda _:pytest.fail("removed listener called"))
    getattr(e,method)("event")

def test_reprioritized_listener_deferred():
    e=PriorityEvents()
    def change(_):
        e.reprioritize(token,5)
    e.listen("event",change,priority=10,once=True)
    token=e.listen("event",lambda _:42,once=True)
    assert e.dispatch("event")==[None]
    assert e.dispatch("event")==[42]

def test_async_callback_rejected():
    async def callback(_):return 1
    e=PriorityEvents()
    e.listen("event",callback)
    with pytest.raises(TypeError):e.dispatch("event")

def test_settled_records_failure_and_continues():
    e=PriorityEvents()
    bad=e.listen("event",fail,once=True)
    good=e.listen("event",lambda _:42,once=True)
    assert e.dispatch_settled("event")=={"results":((good,42),),"errors":{bad:"ValueError"}}

def test_until_preserves_later_once():
    e=PriorityEvents()
    e.listen("event",lambda _:False,priority=10)
    token=e.listen("event",lambda _:42,once=True)
    assert e.dispatch_until("event") is False
    assert e.has_token(token)

def test_new_listener_not_in_snapshot():
    e=PriorityEvents()
    e.listen("event",lambda _:e.listen("event",lambda _:42),once=True)
    assert len(e.dispatch("event"))==1
    assert e.dispatch("event")==[42]

@pytest.mark.parametrize("method",["dispatch","dispatch_settled","dispatch_until"])
def test_invalid_event(method):
    with pytest.raises(ValueError):getattr(PriorityEvents(),method)("")
