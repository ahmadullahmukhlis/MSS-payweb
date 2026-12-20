import pytest
from datetime import datetime,timezone,timedelta
from pyweb.scheduler_run_key import scheduled_run_key
def test_key():
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    k=scheduled_run_key("report",t)
    assert len(k)==64
    assert k==scheduled_run_key("report",t.astimezone(timezone(timedelta(hours=4))))
    assert k!=scheduled_run_key("other",t)
    assert k!=scheduled_run_key("report",t,namespace="other")
    with pytest.raises(ValueError): scheduled_run_key("report",t.replace(tzinfo=None))
