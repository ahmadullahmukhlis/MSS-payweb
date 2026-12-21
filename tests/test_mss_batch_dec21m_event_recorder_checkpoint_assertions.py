from pyweb.event_testing import EventRecorder
import pytest

@pytest.fixture
def r():
    ticks=iter([1,2,3]);rec=EventRecorder(clock=lambda:next(ticks),copy_payload=True)
    rec.record('a',1);rec.record('b',2);rec.record('a',3);return rec

def test_names_since(r):
    assert r.names_since(1)==('b','a')

def test_count_since(r):
    assert r.count_since(1,'a')==1

def test_payloads_since(r):
    assert r.payloads_since(1,'a')==(3,)

def test_assert_count_since(r):
    assert r.assert_count_since(1,'a',1) is None

def test_assert_nothing_since(r):
    assert r.assert_nothing_since(3) is None

def test_assert_payload_since(r):
    assert r.assert_payload_since(1,'a',lambda p:p==3) is None

def test_assert_no_payload_since(r):
    assert r.assert_no_payload_since(1,'a',lambda p:p==1) is None

def test_counts_since(r):
    assert r.counts_since(1)=={'b':1,'a':1}

def test_first_since(r):
    assert r.first_since(1,'a').payload==3

def test_assert_no_names_since(r):
    assert r.assert_no_names_since(1,'c') is None

def test_checkpoint_failures(r):
    with pytest.raises(AssertionError): r.assert_nothing_since(1)
    with pytest.raises(AssertionError): r.assert_count_since(0,'a',1)
    with pytest.raises(ValueError): r.names_since(4)
