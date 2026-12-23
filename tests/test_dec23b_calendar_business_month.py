from pyweb.calendar_month_boundaries import *

def test_shift_month():
    assert shift_month(date(2024,1,31),1)==date(2024,2,29)

def test_month_distance():
    assert month_distance(date(2025,12,1),date(2026,2,1))==2

def test_month_periods():
    assert month_periods(date(2026,1,3),date(2026,2,1))==(date(2026,1,1),date(2026,2,1))

def test_month_business_dates():
    assert date(2026,12,1) not in month_business_dates(date(2026,12,1),holidays=[date(2026,12,1)])

def test_month_first_business_day():
    assert month_first_business_day(date(2026,8,1))==date(2026,8,3)

def test_month_last_business_day():
    assert month_last_business_day(date(2026,10,1))==date(2026,10,30)

def test_month_nth_business_day():
    assert month_nth_business_day(date(2026,8,1),2)==date(2026,8,4)

def test_month_business_days_remaining():
    assert month_business_days_remaining(date(2026,8,31))==0

def test_month_overlap_days():
    assert month_overlap_days(date(2026,2,1),date(2026,1,25),date(2026,2,3))==3

def test_month_billing_fraction():
    assert str(month_billing_fraction(date(2026,2,1),date(2026,2,1),date(2026,2,14)))=="1/2"
