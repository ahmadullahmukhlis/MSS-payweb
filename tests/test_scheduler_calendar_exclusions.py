from datetime import datetime,date,timezone
import pytest
from pyweb.scheduler_calendar_exclusions import CalendarGuard

def test_local_date():
    now=datetime(2026,12,6,22,tzinfo=timezone.utc)
    guard=CalendarGuard(lambda:1,zone="Asia/Kabul",weekdays=[0],clock=lambda:now)
    assert guard()==1
    blocked=CalendarGuard(lambda:1,zone="Asia/Kabul",excluded=[date(2026,12,7)],clock=lambda:now)
    assert blocked() is None
    with pytest.raises(ValueError): guard.permits(datetime(2026,12,7))
