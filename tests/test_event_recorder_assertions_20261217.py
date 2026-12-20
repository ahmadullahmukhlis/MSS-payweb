import pytest
from pyweb import event_testing as m

def test_assert_exact_order():
    r=m.EventRecorder();r.record("a");r.assert_exact_order("a")

def test_assert_nothing_dispatched():
    r=m.EventRecorder();r.assert_nothing_dispatched()

def test_counts():
    r=m.EventRecorder();r.record("a");r.record("a");assert r.counts()=={"a":2}

def test_first_named():
    r=m.EventRecorder();r.record("a",1);r.record("a",2);assert r.first_named("a").payload==1

def test_last_named():
    r=m.EventRecorder();r.record("a",1);r.record("a",2);assert r.last_named("a").payload==2

def test_assert_payload_sequence():
    r=m.EventRecorder();r.record("a",1);r.assert_payload_sequence("a",[1])

def test_assert_only():
    r=m.EventRecorder();r.record("b")
    with pytest.raises(AssertionError):
        r.assert_only("a")

def test_checkpoint():
    r=m.EventRecorder();r.record("a");assert r.checkpoint()==1

def test_since():
    r=m.EventRecorder();r.record("a");c=r.checkpoint();r.record("b");assert [e.name for e in r.since(c)]==["b"]

def test_assert_dispatched_once():
    r=m.EventRecorder();r.record("a");r.assert_dispatched_once("a")
