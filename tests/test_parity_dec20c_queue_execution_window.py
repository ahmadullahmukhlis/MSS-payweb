from datetime import datetime
from zoneinfo import ZoneInfo
from pyweb.queue_execution_window import ExecutionWindow

def test_absolute_deadline():
    zone=ZoneInfo("America/New_York")
    start=datetime(2026,11,1,1,30,tzinfo=zone,fold=0)
    end=datetime(2026,11,1,1,30,tzinfo=zone,fold=1)
    window=ExecutionWindow(start,end)
    assert window.remaining(start)==3600
    assert window.state(end)=="expired"
