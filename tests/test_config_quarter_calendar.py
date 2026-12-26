from datetime import date
import pytest
from pyweb.config_quarter_calendar import *

def test_number(): assert quarter_number(date(2026,1,1),start_month=4)==4
def test_year(): assert fiscal_year(date(2026,1,1),start_month=4)==2025
def test_start(): assert quarter_start(date(2026,1,1),start_month=2)==date(2025,11,1)
def test_shift(): assert shift_quarter(date(2026,12,1),1)==date(2027,1,1)
def test_end(): assert quarter_end(date(9999,12,1))==date(9999,12,31)
def test_days(): assert quarter_days(date(2024,1,1))==91
def test_elapsed(): assert quarter_elapsed(date(2026,1,2))==2
def test_remaining(): assert quarter_remaining(date(2026,3,31))==0
def test_label(): assert quarter_label(date(2026,1,1),start_month=4)=="FY2025-Q4"
def test_same():
    assert same_quarter(date(2026,1,1),date(2026,3,31))
    with pytest.raises(ValueError): quarter_number(date.today(),start_month=0)
