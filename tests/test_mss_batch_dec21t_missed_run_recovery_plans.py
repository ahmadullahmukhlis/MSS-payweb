from pyweb import scheduler_missed_run_policy as m
from datetime import datetime,timedelta,timezone
import pytest
t=datetime(2026,1,1,tzinfo=timezone.utc)
d=timedelta(seconds=10)
now=t+3*d

def test_backlog_has_due():
    assert m.backlog_has_due(t,now,d)

def test_backlog_oldest():
    assert m.backlog_oldest(t,now,d)==t

def test_backlog_lateness():
    assert m.backlog_lateness(t,now+timedelta(seconds=2),d)==timedelta(seconds=2)

def test_backlog_require_limit():
    assert m.backlog_require_limit(t,now,d,maximum=4)==4

def test_backlog_remaining_after():
    assert m.backlog_remaining_after(t,now,d,2)==2

def test_backlog_resume_at():
    assert m.backlog_resume_at(t,now,d,2)==t+2*d

def test_backlog_completion_fraction():
    assert m.backlog_completion_fraction(t,now,d,2)==0.5

def test_backlog_next_wait():
    assert m.backlog_next_wait(t,now,d)==d

def test_backlog_batch_count():
    assert m.backlog_batch_count(t,now,d,batch_size=3)==2

def test_backlog_recovery_report():
    assert m.backlog_recovery_report(t,now,d,limit=2)['resume']==t+2*d
