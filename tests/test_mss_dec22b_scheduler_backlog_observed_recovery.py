from pyweb import scheduler_missed_run_policy as m
from datetime import datetime,timedelta,timezone
a=datetime(2026,1,1,tzinfo=timezone.utc);d=timedelta(seconds=10);now=a+2*d

def test_backlog_recovery_policy():
    assert m.backlog_recovery_policy()['limit']==100

def test_backlog_recovery_admit():
    assert m.backlog_recovery_admit(a,now,d,m.backlog_recovery_policy(limit=2))==(a,a+d)

def test_backlog_recovery_execute():
    assert m.backlog_recovery_execute(a,now,d,lambda v:None,lambda v:None,policy=m.backlog_recovery_policy(limit=2))['cursor']==a+2*d

def test_backlog_cursor_document():
    assert m.backlog_cursor_document(a,d)['interval_us']==10000000

def test_backlog_cursor_restore():
    assert m.backlog_cursor_restore(m.backlog_cursor_document(a,d))==(a,d)

def test_backlog_cursor_advance():
    assert m.backlog_cursor_restore(m.backlog_cursor_advance(m.backlog_cursor_document(a,d),1))[0]==a+d

def test_backlog_cursor_digest():
    assert len(m.backlog_cursor_digest(m.backlog_cursor_document(a,d)))==64

def test_backlog_cursor_verify():
    assert m.backlog_cursor_verify(m.backlog_cursor_document(a,d),m.backlog_cursor_digest(m.backlog_cursor_document(a,d)))==(a,d)

def test_backlog_cursor_report():
    assert m.backlog_cursor_report(m.backlog_cursor_document(a,d),now)['pending']==3

def test_backlog_cursor_require_empty():
    assert m.backlog_cursor_require_empty(m.backlog_cursor_document(a+3*d,d),now)['pending']==0
