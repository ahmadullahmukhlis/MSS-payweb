import pytest
from pyweb import validation_temporal as m
from datetime import datetime,timezone,timedelta

def test_on_or_before():
    assert m.on_or_before("2026-01-01","2026-01-01")

def test_on_or_after():
    assert not m.on_or_after("2026-01-01","2026-01-02")

def test_date_exclusive():
    assert m.date_exclusive("2026-01-02","2026-01-01","2026-01-03")

def test_day_distance():
    assert m.day_distance("2026-01-01","2026-01-03")==2

def test_elapsed_seconds():
    assert m.elapsed_seconds("2026-01-01T00:00:00+00:00","2026-01-01T01:00:00+00:00")==3600

def test_instant_on_or_before():
    assert m.instant_on_or_before("2026-01-01T00:00:00Z","2026-01-01T00:00:00Z")

def test_instant_on_or_after():
    assert not m.instant_on_or_after("2026-01-01T00:00:00Z","2026-01-02T00:00:00Z")

def test_minimum_span():
    assert m.minimum_span("2026-01-01","2026-01-03",2)

def test_duration_between():
    assert m.duration_between("2026-01-01T00:00:00Z","2026-01-01T00:00:01Z",0,1)

def test_maximum_age():
    assert not m.maximum_age("2000-01-01","2026-01-01",25)
