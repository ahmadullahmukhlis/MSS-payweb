from datetime import datetime, timedelta, timezone
import pytest
from pyweb.time_travel import Clock

def test_clock_boundaries_and_deadlines():
    utc = timezone.utc
    base = datetime(2026,12,31,13,45,tzinfo=utc)
    clock = Clock(lambda:base)
    assert clock.start_of_day() == datetime(2026,12,31,tzinfo=utc)
    assert clock.start_of_next_day() == datetime(2027,1,1,tzinfo=utc)
    assert clock.start_of_hour() == datetime(2026,12,31,13,tzinfo=utc)
    assert clock.start_of_month() == datetime(2026,12,1,tzinfo=utc)
    assert clock.start_of_next_month() == datetime(2027,1,1,tzinfo=utc)
    assert clock.remaining(base+timedelta(seconds=5)) == timedelta(seconds=5)
    assert clock.elapsed(base+timedelta(seconds=5)) == timedelta(0)
    assert clock.elapsed(base-timedelta(seconds=5)) == timedelta(seconds=5)
    assert clock.is_between(base,base+timedelta(seconds=1))
    assert not clock.is_between(base-timedelta(seconds=1),base)
    with clock.at_timestamp(0):
        assert clock.now() == datetime(1970,1,1,tzinfo=utc)
        assert clock.advance_to(base) == base
        with pytest.raises(ValueError):
            clock.advance_to(base-timedelta(seconds=1))
    assert clock.now() == base
    with pytest.raises(RuntimeError):
        clock.advance_to(base)
