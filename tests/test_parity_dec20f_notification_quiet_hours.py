from datetime import datetime,time,timezone
from pyweb.notification_quiet_hours import QuietHours

def test_next_available():
    quiet=QuietHours(time(22),time(6),"UTC")
    instant=datetime(2026,1,1,23,tzinfo=timezone.utc)
    assert quiet.next_available(instant)==datetime(2026,1,2,6,tzinfo=timezone.utc)
    ready=datetime(2026,1,2,12,tzinfo=timezone.utc)
    assert quiet.next_available(ready)==ready
