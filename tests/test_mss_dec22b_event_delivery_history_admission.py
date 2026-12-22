from pyweb import event_delivery_attempt as m
from datetime import datetime,timezone,timedelta
import pytest
now=datetime(2026,1,1,tzinfo=timezone.utc)
rows=[m.DeliveryAttempt(1,now,False),m.DeliveryAttempt(2,now+timedelta(seconds=2),True)]

def test_attempt_history_require_backoff():
    assert m.attempt_history_require_backoff(rows)==tuple(rows)

def test_attempt_history_require_deadline():
    assert m.attempt_history_require_deadline(rows,now+timedelta(seconds=3))==tuple(rows)

def test_attempt_history_require_success():
    assert m.attempt_history_require_success(rows).attempt==2

def test_attempt_history_digest():
    assert len(m.attempt_history_digest(rows))==64

def test_attempt_history_verify():
    assert m.attempt_history_verify(rows,m.attempt_history_digest(rows))==tuple(rows)

def test_attempt_history_extension():
    assert m.attempt_history_extension(rows[:1],rows)==(rows[1],)

def test_attempt_history_budget():
    assert m.attempt_history_budget(rows,5)['remaining']==0

def test_attempt_history_fleet():
    assert m.attempt_history_fleet({'a':rows})['a']==tuple(rows)

def test_attempt_history_retry_plan():
    assert m.attempt_history_retry_plan({'a':rows[:1]},now+timedelta(seconds=2))['a']['due']

def test_attempt_history_fleet_report():
    assert m.attempt_history_fleet_report({'a':rows})['attempts']==2
