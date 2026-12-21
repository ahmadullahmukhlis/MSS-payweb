from pyweb import scheduler_nth_weekday as m
from datetime import date
import pytest

def test_first_weekday():
    assert m.first_weekday(2026,1,0)==date(2026,1,5)

def test_last_weekday():
    assert m.last_weekday(2026,1,0)==date(2026,1,26)

def test_weekday_occurrence_count():
    assert m.weekday_occurrence_count(2026,1,0)==4

def test_previous_recurrences():
    assert m.previous_recurrences(date(2026,3,1),0,1,count=2)==(date(2026,2,2),date(2026,1,5))

def test_recurrence_count():
    assert m.recurrence_count(date(2026,1,1),date(2026,3,31),0,1)==3

def test_recurrence_days_until():
    assert m.recurrence_days_until(date(2026,1,1),0,1)==4

def test_recurrence_days_since():
    assert m.recurrence_days_since(date(2026,1,7),0,1)==2

def test_recurrence_months():
    assert m.recurrence_months(2026,0,1)==tuple(range(1,13))

def test_recurrence_intersection():
    assert m.recurrence_intersection(date(2026,1,1),date(2026,1,31),[(0,4),(0,-1)])==(date(2026,1,26),)

def test_recurrence_excluding():
    assert m.recurrence_excluding(date(2026,1,1),date(2026,2,28),0,1,[date(2026,1,5)])==(date(2026,2,2),)
