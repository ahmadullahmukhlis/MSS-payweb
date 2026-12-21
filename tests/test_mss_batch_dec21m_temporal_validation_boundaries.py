from pyweb import validation_temporal as m
from datetime import date
import pytest

def test_same_date():
    assert m.same_date('2026-01-01',date(2026,1,1))

def test_same_instant():
    assert m.same_instant('2026-01-01T12:00:00+04:30','2026-01-01T07:30:00Z')

def test_same_month():
    assert m.same_month('2026-01-01','2026-01-31')

def test_same_iso_week():
    assert m.same_iso_week('2025-12-29','2026-01-04')

def test_is_month_start():
    assert m.is_month_start('2026-02-01')

def test_is_month_end():
    assert m.is_month_end('2024-02-29')

def test_is_weekend():
    assert m.is_weekend('2026-12-19') and m.is_weekend('2026-12-18',(4,5))

def test_date_span_between():
    assert m.date_span_between('2026-01-01','2026-01-03',1,3)

def test_instant_half_open():
    assert m.instant_half_open('2026-01-01T00:00:00Z','2026-01-01T00:00:00Z','2026-01-02T00:00:00Z')

def test_age_between():
    assert m.age_between('2000-12-21','2026-12-21',18,26)
