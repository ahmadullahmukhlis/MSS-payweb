from pyweb.scheduler_duration_budget import DurationBudget
from datetime import timedelta,datetime,timezone
import pytest
d=lambda n:timedelta(seconds=n)
b=DurationBudget(d(10))
t=datetime(2026,1,1,tzinfo=timezone.utc)

def test_remaining_fraction():
    assert b.remaining_fraction(d(2))==0.8

def test_report():
    assert b.report(d(11))=={'remaining':d(0),'exhausted':True,'overrun':d(1)}

def test_allows_at():
    assert b.allows_at(t,t+d(2),d(8))

def test_extend():
    assert b.extend(d(2)).maximum==d(12)

def test_reserve():
    assert b.reserve(d(2),d(3)).maximum==d(5)

def test_admit_prefix():
    assert b.admit_prefix(d(2),[d(3),d(5),d(1)])==2

def test_sequence_report():
    assert b.sequence_report(d(2),[d(3),d(6)])=={'admitted':(d(3),),'deferred':(d(6),),'remaining':d(5)}

def test_overrun_at():
    assert b.overrun_at(t,t+d(12))==d(2)

def test_exhausted_at():
    assert b.exhausted_at(t,t+d(10))

def test_require_sequence():
    assert b.require_sequence(d(2),[d(3),d(4)])==d(1)

def test_reject_sequence():
    with pytest.raises(TimeoutError): b.require_sequence(d(2),[d(9)])
