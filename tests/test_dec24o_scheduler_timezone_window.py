from datetime import datetime,time,date,timezone
from zoneinfo import ZoneInfo
import pytest
from pyweb.scheduler_timezone_window import ExecutionWindow,window_overlap,window_duration,window_bounds,window_remaining,wall_candidates

def test_repeated_hour_range_uses_absolute_time():
    zone=ZoneInfo("America/New_York")
    window=ExecutionWindow(zone.key,time(0),time(3))
    # Equal wall-clock times, one hour apart.
    first=datetime(2026,11,1,1,30,tzinfo=zone,fold=0)
    second=datetime(2026,11,1,1,30,tzinfo=zone,fold=1)
    rows=window_overlap(window,first,second)
    assert rows==((first.astimezone(timezone.utc),second.astimezone(timezone.utc)),)
    assert (rows[0][1]-rows[0][0]).total_seconds()==3600
    assert window_remaining(window,first)-window_remaining(window,second)==3600

def test_reversed_fold_order_rejected():
    zone=ZoneInfo("America/New_York")
    window=ExecutionWindow(zone.key,time(0),time(3))
    first=datetime(2026,11,1,1,15,tzinfo=zone,fold=1)
    second=datetime(2026,11,1,1,45,tzinfo=zone,fold=0)
    with pytest.raises(ValueError):window_overlap(window,first,second)

def test_real_duration_changes_on_dst():
    window=ExecutionWindow("America/New_York",time(0),time(4))
    assert window_duration(window,date(2026,3,8))==3*3600
    assert window_duration(window,date(2026,11,1))==5*3600
    with pytest.raises(ValueError):window_bounds(window,datetime(2026,3,8))
    with pytest.raises(ValueError):wall_candidates(window.zone,datetime(2026,3,8),time(1))
