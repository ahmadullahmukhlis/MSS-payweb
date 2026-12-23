from datetime import datetime, timedelta, timezone
import pytest
from pyweb.time_window import TimeWindow


def window(start, end):
    base = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return TimeWindow(base + timedelta(minutes=start), base + timedelta(minutes=end))


def test_interval_operations():
    a, b = window(0, 60), window(20, 40)
    assert a.duration() == timedelta(hours=1)
    assert a.contains_window(b)
    assert a.touches(window(60, 70))
    assert a.merge(window(60, 70)) == window(0, 70)
    assert a.gap(window(70, 80)) == window(60, 70)
    assert a.gap(b) is None
    assert a.subtract(b) == (window(0, 20), window(40, 60))
    assert b.subtract(a) == ()
    assert a.shift(timedelta(minutes=10)) == window(10, 70)
    assert a.split_at(b.start) == (window(0, 20), window(20, 60))
    assert a.split_every(timedelta(minutes=25)) == (window(0,25), window(25,50), window(50,60))
    assert a.overlap_duration(b) == timedelta(minutes=20)
    assert a.overlap_duration(window(60, 90)) == timedelta(0)
    with pytest.raises(ValueError):
        a.merge(window(70, 80))
    with pytest.raises(ValueError):
        a.split_at(a.end)
    with pytest.raises(ValueError):
        a.split_every(timedelta(seconds=1), maximum=10)
