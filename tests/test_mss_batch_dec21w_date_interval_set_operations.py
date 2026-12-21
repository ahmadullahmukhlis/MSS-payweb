from pyweb import validation_date_interval as m
from datetime import date
import pytest
a=('2026-01-01','2026-01-05')
b=('2026-01-04','2026-01-08')

def test_checked_interval():
    assert m.checked_interval(a)==(date(2026,1,1),date(2026,1,5))

def test_date_interval_contains():
    assert m.date_interval_contains(a,('2026-01-02','2026-01-04'))

def test_date_interval_gap():
    assert m.date_interval_gap(a,('2026-01-07','2026-01-09'))==1

def test_date_interval_union():
    assert m.date_interval_union(a,b)==((date(2026,1,1),date(2026,1,8)),)

def test_date_interval_subtract():
    assert m.date_interval_subtract(a,b)==((date(2026,1,1),date(2026,1,3)),)

def test_date_interval_merge_many():
    assert m.date_interval_merge_many([b,a])==m.date_interval_union(a,b)

def test_date_interval_total_days():
    assert m.date_interval_total_days([a,b])==8

def test_date_interval_exclude_dates():
    assert len(m.date_interval_exclude_dates(a,['2026-01-01']))==4

def test_date_interval_coverage():
    assert m.date_interval_coverage(a,[b])==m.date_interval_coverage(a,[b,b])

def test_date_interval_split():
    assert m.date_interval_split(a,'2026-01-03')[1][0]==date(2026,1,3)
