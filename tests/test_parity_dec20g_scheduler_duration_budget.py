from datetime import datetime,timedelta,timezone
from pyweb.scheduler_duration_budget import DurationBudget

def test_deadline():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    budget=DurationBudget(timedelta(seconds=30))
    assert budget.deadline(start)==start+timedelta(seconds=30)
    assert budget.remaining_at(start,start+timedelta(seconds=10))==timedelta(seconds=20)
    assert budget.remaining_at(start,start+timedelta(seconds=40))==timedelta(0)
