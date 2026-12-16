from pyweb.services import Events
from unittest.mock import Mock

def test_names():
    events=Events();events.listen("a",lambda p:p)
    assert events.event_names()==("a",)

def test_count():
    events=Events();events.listen("a",lambda p:p);events.listen("a",lambda p:p)
    assert events.listener_count("a")==2

def test_has():
    events=Events();assert not events.has_listeners("a")
    events.listen("a",lambda p:p);assert events.has_listeners("a")

def test_once():
    events=Events();events.listen_once("a",lambda p:p+1)
    assert events.dispatch("a",1)==[2]
    assert events.dispatch("a",1)==[]

def test_until():
    events=Events();last=Mock()
    events.listen("a",lambda p:None);events.listen("a",lambda p:False);events.listen("a",last)
    assert events.dispatch_until("a") is False
    last.assert_not_called()
