from datetime import date
import pytest
from pyweb import calendar_periods as c
@pytest.fixture
def d(): return date(2024,2,15)

def test_month_bounds(d):
    assert c.month_bounds(d)==(date(2024,2,1),date(2024,2,29))

def test_quarter_bounds(d):
    assert c.quarter_bounds(d)==(date(2024,1,1),date(2024,3,31))

def test_year_bounds(d):
    assert c.year_bounds(d)==(date(2024,1,1),date(2024,12,31))

def test_iso_week_key(d):
    assert c.iso_week_key(d)=="2024-W07"

def test_month_key(d):
    assert c.month_key(d)=="2024-02"

def test_quarter_key(d):
    assert c.quarter_key(d)=="2024-Q1"

def test_date_in_range(d):
    assert c.date_in_range(d,date(2024,2,1),date(2024,2,29))

def test_inclusive_day_count(d):
    assert c.inclusive_day_count(d,d)==1

def test_subtract_date_interval(d):
    assert c.subtract_date_interval(date(2024,2,1),date(2024,2,29),d,d)==((date(2024,2,1),date(2024,2,14)),(date(2024,2,16),date(2024,2,29)))

def test_merge_date_intervals(d):
    assert c.merge_date_intervals([(d,d),(date(2024,2,16),date(2024,2,17))])==((d,date(2024,2,17)),)
