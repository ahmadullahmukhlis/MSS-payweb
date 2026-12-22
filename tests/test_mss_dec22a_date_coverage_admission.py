from pyweb import validation_date_interval as m
from datetime import date
from fractions import Fraction
import pytest
bounds=('2026-01-01','2026-01-10')
covered=[('2026-01-02','2026-01-04'),('2026-01-06','2026-01-08')]

def test_date_interval_missing():
    assert m.date_interval_missing(bounds,covered)[0]==(date(2026,1,1),date(2026,1,1))

def test_date_interval_clip_many():
    assert len(m.date_interval_clip_many(bounds,covered))==2

def test_date_interval_require_covered():
    assert m.date_interval_require_covered(bounds,[bounds])==m.checked_interval(bounds)

def test_date_interval_coverage_report():
    assert m.date_interval_coverage_report(bounds,covered)['missing']==4

def test_date_interval_partition():
    assert len(m.date_interval_partition(bounds,days=3))==4

def test_date_interval_require_disjoint():
    assert len(m.date_interval_require_disjoint(covered))==2

def test_date_interval_overlap_days():
    assert m.date_interval_overlap_days(bounds,covered[0])==3

def test_date_interval_coverage_delta():
    assert m.date_interval_coverage_delta(bounds,covered,[bounds])==Fraction(2,5)

def test_date_interval_require_fraction():
    assert m.date_interval_require_fraction(bounds,covered,'0.6')==Fraction(3,5)

def test_date_interval_missing_days():
    assert len(m.date_interval_missing_days(bounds,covered))==4

def test_partition_budget():
    with pytest.raises(ValueError): m.date_interval_partition(bounds,days=1,maximum=2)
