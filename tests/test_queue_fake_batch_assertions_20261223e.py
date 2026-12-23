import pytest
from pyweb.queue_test_dispatch_recorder import RecordingQueue
@pytest.fixture
def q():
    obj=RecordingQueue(limit=4);obj.register('email',lambda p:p);obj.register('report',lambda p:p);return obj

def test_dispatch_batch(q):
    assert q.dispatch_batch([('email',{},0),('report',{},2)])==(1,2)

def test_record_at(q):
    q.dispatch('email',{'x':1});assert q.record_at(1)==('email',{'x':1},0)

def test_dispatch_counts(q):
    q.dispatch('email');assert q.dispatch_counts()=={'email':1}

def test_assert_counts(q):
    q.dispatch('email');q.assert_counts({'email':1,'report':0})

def test_assert_since_sequence(q):
    i=q.checkpoint();q.dispatch('email');q.assert_since_sequence(i,'email')

def test_assert_before(q):
    q.dispatch('email');q.dispatch('report');q.assert_before('email','report')

def test_assert_matching(q):
    q.dispatch('email',{'a':1});assert len(q.assert_matching('email',lambda p:p['a']==1))==1

def test_delayed_records(q):
    q.dispatch('email',delay=3);assert q.delayed_records()[0][2]==3

def test_assert_delay_budget(q):
    q.dispatch('email',delay=3)
    with pytest.raises(AssertionError):q.assert_delay_budget(2)

def test_recording_report(q):
    q.dispatch('email',delay=3);assert q.recording_report()['remaining']==3
