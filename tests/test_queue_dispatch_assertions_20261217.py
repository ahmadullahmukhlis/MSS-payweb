import pytest
from pyweb import queue_test_dispatch_recorder as m
def recorder():
    q=m.RecordingQueue()
    q.register("mail",lambda p:None)
    q.dispatch("mail",{"id":1},delay=2)
    return q

def test_snapshot():
    assert recorder().snapshot()==(("mail",{"id":1},2),)

def test_matching():
    assert len(recorder().matching("mail",delay=2))==1

def test_dispatch_count():
    assert recorder().dispatch_count("unknown")==0

def test_payloads():
    assert recorder().payloads("mail")==({"id":1},)

def test_assert_not_dispatched():
    recorder().assert_not_dispatched("unknown")

def test_assert_payload():
    recorder().assert_payload("mail",{"id":1})

def test_assert_delayed():
    recorder().assert_delayed("mail",2)

def test_assert_sequence():
    recorder().assert_sequence("mail")

def test_remaining_capacity():
    assert recorder().remaining_capacity()==999

def test_drain():
    q=recorder();assert len(q.drain())==1 and q.dispatch_count()==0
