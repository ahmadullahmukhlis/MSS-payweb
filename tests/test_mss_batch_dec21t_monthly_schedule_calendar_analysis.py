from pyweb import scheduler_month_day_policy as m
from datetime import date
import pytest
a=date(2026,1,1);b=date(2026,3,31)

def test_monthly_date_count():
    assert m.monthly_date_count(a,b,31)==2

def test_monthly_date_first():
    assert m.monthly_date_first(a,b,31)==date(2026,1,31)

def test_monthly_date_last():
    assert m.monthly_date_last(a,b,31)==b

def test_monthly_date_gaps():
    assert m.monthly_date_gaps(a,b,31)==(59,)

def test_monthly_date_intersection():
    assert m.monthly_date_intersection(a,b,30,31,missing='last')==(date(2026,2,28),)

def test_monthly_date_exclusions():
    assert m.monthly_date_exclusions(a,b,31,[b])==(date(2026,1,31),)

def test_monthly_date_quarters():
    assert len(m.monthly_date_quarters(2026,31)[1])==2

def test_monthly_date_require():
    assert m.monthly_date_require(b,31)==b

def test_monthly_date_previous_delay():
    assert m.monthly_date_previous_delay(date(2026,2,1),31)==1

def test_monthly_date_collision_report():
    assert m.monthly_date_collision_report(a,b,[30,31],missing='last')=={date(2026,2,28):(30,31)}
