from datetime import date
import pytest
from pyweb.config_iso_week_calendar import *
D=date(2021,1,1)
def test_identity(): assert week_identity(D)==(2020,53)
def test_start(): assert week_start(D)==date(2020,12,28)
def test_end(): assert week_end(D)==date(2021,1,3)
def test_date(): assert week_date(2020,53,5)==D
def test_weeks(): assert weeks_in_year(2020)==53
def test_label(): assert week_label(D)=="2020-W53"
def test_shift(): assert shift_week(D,1)==date(2021,1,4)
def test_distance(): assert week_distance(D,date(2021,1,4))==1
def test_dates(): assert week_dates(D)[4]==D
def test_range():
    assert week_range(D,date(2021,1,4))==(date(2020,12,28),date(2021,1,4))
    with pytest.raises(ValueError): week_range(D,date(2021,1,4),limit=1)
