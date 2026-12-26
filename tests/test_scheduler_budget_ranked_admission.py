from datetime import timedelta
import pytest
from pyweb.scheduler_duration_budget import DurationBudget,duration_priority_plan

def test_priority_and_fit():
    s=lambda n:timedelta(seconds=n)
    budget=DurationBudget(s(10))
    estimates={"large":s(20),"a":s(4),"b":s(3),"c":s(4)}
    report=duration_priority_plan(budget,estimates,{"large":5,"a":4,"b":4,"c":2})
    assert report["selected"]==("a","b")
    assert report["deferred"]==("large","c")
    assert report["remaining"]==s(3) and report["allocated"]==s(7)
    with pytest.raises(ValueError):duration_priority_plan(budget,estimates,{})
