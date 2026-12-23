import pytest
from pyweb.services import Events

@pytest.fixture
def events():
    return Events()


def test_prepend_listener(events):
    assert events.prepend_listener("a", str) is str and events.listeners("a") == (str,)

def test_listen_many(events):
    assert events.listen_many("a", [str, repr]) == 2

def test_subscribe(events):
    assert hasattr(events.subscribe("a", str), "__enter__")

def test_dispatch_filtered(events):
    assert events.listen_many("a", [str, repr]) == 2 and events.dispatch_filtered("a", 1, predicate=lambda fn: fn is str) == ["1"]

def test_dispatch_reduce(events):
    assert events.listen_many("a", [lambda n: n+1, lambda n: n+2]) == 2 and events.dispatch_reduce("a", 2, lambda a,b: a+b, 0) == 7

def test_dispatch_until_false(events):
    assert events.listen_many("a", [lambda x: False, lambda x: 1]) == 2 and not events.dispatch_until_false("a")

def test_event_names_under(events):
    assert events.listen_many("order.created", [str]) == 1 and events.event_names_under("order.") == ("order.created",)

def test_dispatch_required(events):
    assert events.listen_many("a", [str]) == 1 and events.dispatch_required("a", 2) == ["2"]

def test_listen_when(events):
    assert callable(events.listen_when("a", lambda n: n>0, str)) and events.dispatch("a", -1) == [None] and events.dispatch("a", 2) == ["2"]

def test_forget_listener(events):
    assert events.listen_many("a", [str, repr]) == 2 and events.listen_many("b", [str]) == 1 and events.forget_listener(str) == 2

def test_scoped_listener_cleanup(events):
    events.listen("a", str)
    with events.subscribe("a", str):
        assert events.dispatch("a", 3) == ["3", "3"]
    assert events.dispatch("a", 3) == ["3"]

def test_required_event(events):
    with pytest.raises(LookupError):
        events.dispatch_required("missing")
