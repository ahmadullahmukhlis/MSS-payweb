from pyweb import queue_failure_envelope as m
from datetime import datetime,timezone,timedelta
import pytest
now=datetime(2026,1,1,tzinfo=timezone.utc)
rows=[m.FailureEnvelope('a',1,'ValueError',now),m.FailureEnvelope('a',2,'TypeError',now+timedelta(seconds=1)),m.FailureEnvelope('b',1,'ValueError',now)]

def test_failure_attempt_index():
    assert len(m.failure_attempt_index(rows))==3

def test_failure_attempt_gaps():
    assert m.failure_attempt_gaps(rows)=={'a':(),'b':()}

def test_failure_require_monotonic():
    assert m.failure_require_monotonic(rows)==tuple(rows)

def test_failure_first_by_job():
    assert m.failure_first_by_job(rows)['a'].attempt==1

def test_failure_span_seconds():
    assert m.failure_span_seconds(rows)=={'a':1,'b':0}

def test_failure_error_transitions():
    assert m.failure_error_transitions(rows)['a']==(('ValueError','TypeError'),)

def test_failure_retry_allowlist():
    assert m.failure_retry_allowlist(rows,3,['ValueError'])==('b',)

def test_failure_require_retry_allowed():
    assert m.failure_require_retry_allowed(rows,'b',3,['ValueError'])=='b'

def test_failure_history_digest():
    assert m.failure_history_digest(rows)==m.failure_history_digest(rows[::-1])

def test_failure_history_audit():
    assert m.failure_history_audit(rows,2)['exhausted']==('a',)

def test_duplicate_attempt():
    with pytest.raises(ValueError): m.failure_attempt_index([rows[0],rows[0]])
