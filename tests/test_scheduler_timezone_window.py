from datetime import datetime,time,timezone
from pyweb.scheduler_timezone_window import ExecutionWindow

def test_overnight():
    window=ExecutionWindow("UTC",time(22),time(2),weekdays=[0])
    assert window.allows(datetime(2026,1,5,23,tzinfo=timezone.utc))
    assert window.allows(datetime(2026,1,6,1,tzinfo=timezone.utc))
    assert not window.allows(datetime(2026,1,6,3,tzinfo=timezone.utc))
