import pytest
from pyweb import retry_scheduling as m

def test_retry_after_delay():
    from datetime import datetime,timezone
    assert m.retry_after_delay("Thu, 17 Dec 2026 00:00:05 GMT",datetime(2026,12,17,tzinfo=timezone.utc))==5

def test_bounded_retry_after():
    from datetime import datetime,timezone
    assert m.bounded_retry_after("900",datetime.now(timezone.utc),60)==60

def test_retry_offsets():
    assert m.retry_offsets([1,2,3])==(1,3,6)

def test_fit_retry_budget():
    assert m.fit_retry_budget([1,2,4],3)==(1,2)

def test_attempts_within_budget():
    assert m.attempts_within_budget([1,2,4],3)==3

def test_retry_deadlines():
    from datetime import datetime,timezone,timedelta
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    assert m.retry_deadlines(start,[2,3])[-1]==start+timedelta(seconds=5)

def test_retry_schedule():
    assert m.retry_schedule(m.exponential_delay,5,1,8,7)==(1,2,4)

def test_jittered_schedule():
    import random
    assert all(0<=v<=2 for v in m.jittered_schedule([2,2],random.Random(1)))

def test_next_retry_delay():
    assert m.next_retry_delay(m.fixed_delay,2,2,5,4,5) is None

def test_retry_plan_summary():
    assert m.retry_plan_summary([1,2])=={"retries":2,"attempts":3,"total_delay":3,"maximum_delay":2}
