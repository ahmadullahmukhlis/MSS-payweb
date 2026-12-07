import pytest
from pyweb.event_testing import *
@pytest.fixture
def r():
    recorder=EventRecorder()
    recorder.record("a",1)
    return recorder

def test_record(r):
    assert r.record('b',2) is None and r.count('b')==1

def test_all(r):
    assert len(r.all())==1

def test_named(r):
    assert r.named('a')[0].name=='a'

def test_count(r):
    assert r.count('a')==1

def test_names(r):
    assert r.names()==['a']

def test_payloads(r):
    assert r.payloads('a')==[1]

def test_clear(r):
    assert r.clear() is None and r.all()==()

def test_assert_dispatched(r):
    assert r.assert_dispatched('a') is None

def test_assert_not_dispatched(r):
    assert r.assert_not_dispatched('b') is None

def test_assert_count(r):
    assert r.assert_count('a',1) is None

def test_assert_order(r):
    assert r.record('b') is None and r.assert_order('a','b') is None

def test_assert_payload(r):
    assert r.assert_payload('a',lambda v:v==1) is None
