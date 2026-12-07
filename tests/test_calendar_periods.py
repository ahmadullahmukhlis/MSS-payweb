import pytest
from pyweb.calendar_periods import *
D=date(2024,2,14)

def test_month_start():
    assert month_start(D)==date(2024,2,1)

def test_month_end():
    assert month_end(D)==date(2024,2,29)

def test_quarter_start():
    assert quarter_start(D)==date(2024,1,1)

def test_quarter_end():
    assert quarter_end(D)==date(2024,3,31)

def test_week_start():
    assert week_start(D)==date(2024,2,12)

def test_week_end():
    assert week_end(D)==date(2024,2,18)

def test_year_start():
    assert year_start(D)==date(2024,1,1)

def test_year_end():
    assert year_end(D)==date(2024,12,31)

def test_add_months():
    assert add_months(date(2024,1,31),1)==date(2024,2,29)

def test_days_between():
    assert days_between(D,D+timedelta(days=2))==2

def test_dates_between():
    assert len(dates_between(D,D))==1

def test_business_days():
    assert business_days(date(2024,2,16),date(2024,2,19),[date(2024,2,19)])==[date(2024,2,16)]
