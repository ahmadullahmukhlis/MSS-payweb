from datetime import date,datetime,timezone
from pyweb.scheduler_calendar_exclusions import CalendarGuard

def test_explicit_calendar_inclusion():
    sunday=date(2026,1,4)
    guard=CalendarGuard(lambda:None,weekdays=[0],included=[sunday])
    assert guard.permits_date(sunday)
    assert guard.denial_reasons(datetime(2026,1,4,tzinfo=timezone.utc))==()
    assert guard.with_weekdays([1]).permits_date(sunday)
    assert not guard.with_exclusions([sunday]).permits_date(sunday)
