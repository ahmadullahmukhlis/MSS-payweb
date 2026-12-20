import pytest
from pyweb import testing_event_recording_listener as m
class Bus:
    def __init__(self):self.callbacks={}
    def listen(self,n,c):self.callbacks[n]=c
def recorder():
    r=m.EventRecorder();b=Bus();r.attach(b,"a");b.callbacks["a"]({"x":1});return r

def test_snapshot():
    r=recorder();s=r.snapshot();s[0][1]["x"]=2;assert r.snapshot()[0][1]["x"]==1

def test_event_names():
    assert recorder().event_names()==("a",)

def test_counts():
    assert recorder().counts()=={"a":1}

def test_payloads():
    assert recorder().payloads("a")==({"x":1},)

def test_assert_not_emitted():
    with pytest.raises(AssertionError):recorder().assert_not_emitted("a")

def test_assert_sequence():
    with pytest.raises(AssertionError):recorder().assert_sequence(["b"])

def test_assert_payload():
    assert recorder().assert_payload("a",{"x":1})

def test_checkpoint():
    assert recorder().checkpoint()==1

def test_since():
    assert recorder().since(1)==()

def test_drain():
    r=recorder();assert len(r.drain())==1 and r.snapshot()==()
