from pyweb import scheduler_calendar_exclusions as m
from datetime import date,datetime,timezone
g=m.CalendarGuard(lambda:1,weekdays=[0,1],excluded=[date(2026,1,5)],included=[date(2026,1,4)])

def test_calendar_policy_document():
    assert m.calendar_policy_document(g)['included']==['2026-01-04']

def test_calendar_policy_restore():
    assert m.calendar_policy_restore(m.calendar_policy_document(g),lambda:1).permits_date(date(2026,1,4))

def test_calendar_policy_digest():
    assert len(m.calendar_policy_digest(g))==64

def test_calendar_policy_verify():
    assert m.calendar_policy_verify(m.calendar_policy_document(g),m.calendar_policy_digest(g),lambda:1).zone.key=='UTC'

def test_calendar_policy_changes():
    assert m.calendar_policy_changes(g,g.with_weekdays([1]))['weekdays']==([0,1],[1])

def test_calendar_policy_restrict_range():
    assert m.calendar_policy_restrict_range(g,g,date(2026,1,1),date(2026,1,6))['added']==()

def test_calendar_policy_require_count():
    assert len(m.calendar_policy_require_count(g,date(2026,1,1),date(2026,1,6),2))==2

def test_calendar_policy_intersection_report():
    assert m.calendar_policy_intersection_report([g,g],date(2026,1,1),date(2026,1,6))['count']==2

def test_calendar_policy_run_required():
    assert m.calendar_policy_run_required(g,datetime(2026,1,4,tzinfo=timezone.utc))==1

def test_calendar_policy_next_batch():
    assert m.calendar_policy_next_batch(g,date(2026,1,4),count=1)==(date(2026,1,4),)
