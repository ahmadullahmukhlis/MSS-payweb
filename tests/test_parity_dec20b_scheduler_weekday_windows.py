from datetime import datetime,time,timezone
import pytest
from pyweb.scheduler_weekday_windows import WeekdayWindow

def test_overnight_weekday():
    window=WeekdayWindow(frozenset({0}),time(22),time(2),overnight=True)
    assert window.contains(datetime(2026,1,5,23,tzinfo=timezone.utc))
    assert window.contains(datetime(2026,1,6,1,tzinfo=timezone.utc))
    assert not window.contains(datetime(2026,1,6,2,tzinfo=timezone.utc))
    with pytest.raises(ValueError):
        WeekdayWindow(frozenset({0}),time(22),time(2))
