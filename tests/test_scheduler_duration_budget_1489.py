import pytest
from datetime import timedelta
from pyweb.scheduler_duration_budget import DurationBudget

def test_budget():
    d=timedelta(seconds=10)
    b=DurationBudget(d)
    assert b.remaining(timedelta(0))==d
    assert b.remaining(d*2)==timedelta(0)
    assert b.exhausted(d)
    assert b.allows(d/2,d/2)
    assert not b.allows(d/2,d)
    with pytest.raises(ValueError): DurationBudget(timedelta(0))
    with pytest.raises(ValueError): b.remaining(-d)
