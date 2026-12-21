from pyweb.event_testing import EventRecorder

def test_total():
    r=EventRecorder(clock=lambda:1)
    r.record('a',1);r.record('b',2);r.record('a',3)
    assert r.total()==3

def test_unique_names():
    r=EventRecorder(clock=lambda:1)
    r.record('a',1);r.record('b',2);r.record('a',3)
    assert r.unique_names()==('a','b')

def test_assert_total():
    r=EventRecorder(clock=lambda:1)
    r.record('a',1);r.record('b',2);r.record('a',3)
    assert r.assert_total(3) is None

def test_assert_at_least():
    r=EventRecorder(clock=lambda:1)
    r.record('a',1);r.record('b',2);r.record('a',3)
    assert r.assert_at_least('a',2) is None

def test_assert_at_most():
    r=EventRecorder(clock=lambda:1)
    r.record('a',1);r.record('b',2);r.record('a',3)
    assert r.assert_at_most('b',1) is None

def test_assert_all_payloads():
    r=EventRecorder(clock=lambda:1)
    r.record('a',1);r.record('b',2);r.record('a',3)
    assert r.assert_all_payloads('a',lambda v:v%2==1) is None

def test_assert_no_payload():
    r=EventRecorder(clock=lambda:1)
    r.record('a',1);r.record('b',2);r.record('a',3)
    assert r.assert_no_payload('a',lambda v:v==2) is None

def test_between():
    r=EventRecorder(clock=lambda:1)
    r.record('a',1);r.record('b',2);r.record('a',3)
    assert len(r.between(0,1))==3

def test_assert_since():
    r=EventRecorder(clock=lambda:1)
    r.record('a',1);r.record('b',2);r.record('a',3)
    assert r.assert_since(1,'b','a') is None

def test_assert_monotonic():
    r=EventRecorder(clock=lambda:1)
    r.record('a',1);r.record('b',2);r.record('a',3)
    assert r.assert_monotonic() is None
