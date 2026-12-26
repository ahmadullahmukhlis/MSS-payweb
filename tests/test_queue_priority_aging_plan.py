import pytest
from pyweb.queue_job_priority_policy import PriorityPolicy,priority_aging_plan

def test_aging_and_stable_ties():
    jobs=[{"id":1,"priority":20,"wait_seconds":600},{"id":2,"priority":60,"wait_seconds":0},{"id":3,"priority":60,"wait_seconds":0}]
    report=priority_aging_plan(PriorityPolicy(),jobs,increment=5,limit=2)
    assert [r["job"]["id"] for r in report["selected"]]==[1,2]
    assert report["selected"][0]["effective_priority"]==70
    assert report["deferred"][0]["job"]["id"]==3
    assert jobs[0]["priority"]==20

def test_invalid_and_cap():
    assert priority_aging_plan(PriorityPolicy(),[{"wait_seconds":10000}])["selected"][0]["effective_priority"]==100
    with pytest.raises(ValueError):priority_aging_plan(PriorityPolicy(),[{"wait_seconds":float("nan")}])
