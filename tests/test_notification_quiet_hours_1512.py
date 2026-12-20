import pytest
from datetime import datetime,time,timezone
from pyweb.notification_quiet_hours import QuietHours
def test_quiet():
    q=QuietHours(time(22),time(7),"UTC")
    t=lambda h:datetime(2026,1,1,h,tzinfo=timezone.utc)
    assert q.is_quiet(t(22))
    assert q.is_quiet(t(6))
    assert not q.is_quiet(t(7))
    assert not q.is_quiet(t(12))
    assert QuietHours(time(9),time(17),"UTC").is_quiet(t(12))
    with pytest.raises(ValueError): q.is_quiet(datetime(2026,1,1))
