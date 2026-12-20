import pytest
from datetime import datetime,time,timezone
from pyweb.scheduler_weekday_windows import WeekdayWindow
def test_window():
    w=WeekdayWindow({0},time(9),time(17))
    assert w.contains(datetime(2026,1,5,9,tzinfo=timezone.utc))
    assert not w.contains(datetime(2026,1,5,17,tzinfo=timezone.utc))
    assert not w.contains(datetime(2026,1,6,10,tzinfo=timezone.utc))
    assert not w.contains(datetime(2026,1,5,8,tzinfo=timezone.utc))
    with pytest.raises(ValueError): WeekdayWindow({7},time(9),time(17))
