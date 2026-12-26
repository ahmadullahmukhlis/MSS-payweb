from datetime import date
import pytest
from pyweb.config_weekday_schedule import *

def test_weekdays():
    assert weekdays([0, 0, 6]) == {0,6}
    with pytest.raises(ValueError): weekdays([True])

def test_active(): assert active_on(date(2026,12,28),[0])
def test_next(): assert next_active(date(2026,12,28),[0]) == date(2027,1,4)
def test_previous(): assert previous_active(date(2026,12,28),[0]) == date(2026,12,21)
def test_count(): assert count_active(date(2026,12,28),date(2027,1,4),[0,1]) == 2
def test_inactive(): assert inactive_days([0]) == {1,2,3,4,5,6}
def test_union(): assert union_days([0],[1]) == {0,1}
def test_intersection(): assert intersect_days([0,1],[1,2]) == {1}
def test_shift(): assert shift_days([6],1) == {0}
def test_dates():
    assert active_dates(date(2026,12,28),date(2027,1,4),[0]) == (date(2026,12,28),)
    with pytest.raises(ValueError): active_dates(date(2026,12,28),date(2027,1,4),[0],limit=0)
