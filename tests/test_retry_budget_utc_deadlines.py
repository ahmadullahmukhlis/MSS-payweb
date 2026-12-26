from datetime import datetime,timezone
from zoneinfo import ZoneInfo
from pyweb.http_retry_after import retry_budget_deadline,retry_budget_policy

def test_retry_across_clock_fold():
    zone=ZoneInfo("America/New_York")
    now=datetime(2026,11,1,1,59,tzinfo=zone,fold=0)
    deadline=datetime(2026,11,1,1,2,tzinfo=zone,fold=1)
    policy=retry_budget_policy(maximum_delay=180)
    result=retry_budget_deadline("120",[],policy,now=now,deadline=deadline)
    assert result.astimezone(timezone.utc)==datetime(2026,11,1,6,1,tzinfo=timezone.utc)
    assert retry_budget_deadline("181",[],policy,now=now,deadline=deadline) is None
