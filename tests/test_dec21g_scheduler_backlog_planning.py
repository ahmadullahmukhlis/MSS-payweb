from datetime import datetime,timedelta,timezone

from pyweb.scheduler_missed_run_policy import backlog_count, latest_due, next_due, backlog_plan, backlog_cursor, backlog_age, recent_due, due_within, backlog_batches, backlog_is_overdue

def test_backlog_count():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    step=timedelta(minutes=1)
    now=start+3*step
    assert backlog_count(start,now,step)==4


def test_latest_due():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    step=timedelta(minutes=1)
    now=start+3*step
    assert latest_due(start,now,step)==now


def test_next_due():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    step=timedelta(minutes=1)
    now=start+3*step
    assert next_due(start,now,step)==now+step


def test_backlog_plan():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    step=timedelta(minutes=1)
    now=start+3*step
    assert backlog_plan(start,now,step,limit=2)['remaining']==2


def test_backlog_cursor():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    step=timedelta(minutes=1)
    now=start+3*step
    assert backlog_cursor(start,now,step,limit=2)==start+2*step


def test_backlog_age():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    step=timedelta(minutes=1)
    now=start+3*step
    assert backlog_age(start,now,step)==3*step


def test_recent_due():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    step=timedelta(minutes=1)
    now=start+3*step
    assert recent_due(start,now,step,limit=2)==(now-step,now)


def test_due_within():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    step=timedelta(minutes=1)
    now=start+3*step
    assert due_within(start,now,step,step)==(now-step,now)


def test_backlog_batches():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    step=timedelta(minutes=1)
    now=start+3*step
    assert len(backlog_batches(start,now,step,batch_size=3))==2


def test_backlog_is_overdue():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    step=timedelta(minutes=1)
    now=start+3*step
    assert backlog_is_overdue(start,now,step,2*step)
