import pytest
from datetime import date
from pyweb import calendar_periods as c
D=date
def test_dates(): assert c.business_dates(D(2026,1,2),D(2026,1,5))==(D(2026,1,2),D(2026,1,5))
def test_after(): assert c.business_day_on_or_after(D(2026,1,3))==D(2026,1,5)
def test_before(): assert c.business_day_on_or_before(D(2026,1,3))==D(2026,1,2)
def test_bounds(): assert c.business_month_bounds(D(2026,1,15),[D(2026,1,1)])==(D(2026,1,2),D(2026,1,30))
def test_quarter(): assert c.business_quarter_count(D(2026,1,1))==64
def test_due(): assert c.business_due_date(D(2026,1,3),1)==D(2026,1,6)
def test_overlap():
    assert c.date_overlap(D(2026,1,1),D(2026,1,5),D(2026,1,5),D(2026,1,7))==(D(2026,1,5),D(2026,1,5))
    assert c.date_overlap(D(2026,1,1),D(2026,1,2),D(2026,1,5),D(2026,1,7)) is None
def test_fiscal_month(): assert c.fiscal_month(D(2026,1,1),4)==10
def test_fiscal_key(): assert c.fiscal_period_key(D(2026,1,1),4)==(2025,10)
def test_weekday(): assert c.nth_weekday(2026,2,0,2)==D(2026,2,9) and c.nth_weekday(2026,2,0,5) is None
