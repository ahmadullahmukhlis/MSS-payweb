import pytest
from pyweb import validation_temporal as t

def test_schedule_validation():
    assert t.valid_local_time("23:59:59")
    assert not t.valid_local_time("24:00")
    assert not t.valid_local_time("12:00+04:30")
    assert t.local_time_between("01:00","22:00","03:00",wrap_midnight=True)
    assert not t.local_time_between("12:00","22:00","03:00",wrap_midnight=True)
    assert t.date_ranges_overlap("2026-12-01","2026-12-05","2026-12-05","2026-12-08")
    a="2026-12-01T00:00:00Z";b="2026-12-01T01:00:00Z";c="2026-12-01T02:00:00Z"
    assert not t.instant_ranges_overlap(a,b,b,c)
    assert t.instant_ranges_overlap(a,c,b,c)
    assert t.date_range_contains("2026-12-01","2026-12-31","2026-12-05","2026-12-07")
    assert t.instant_range_contains(a,c,b,c)
    assert t.date_not_in("2026-12-01",["2026-12-02"])
    assert not t.date_not_in("2026-12-01",["2026-12-01"])
    assert t.date_within_days("2026-12-05","2026-12-01",future=4)
    assert t.instant_within_window(b,a,future_seconds=3600)
    assert t.dates_strictly_ordered(["2026-12-01","2026-12-02"])
    assert not t.dates_strictly_ordered(["2026-12-01","2026-12-01"])
    with pytest.raises(ValueError): t.local_time_between("01:00","22:00","03:00")
    with pytest.raises(ValueError): t.instant_ranges_overlap(b,a,b,c)
