from itertools import repeat
import pytest
from pyweb.queue_job_priority_policy import PriorityPolicy

def test_stable_order():
    jobs=[{"id":1,"priority":10},{"id":2,"priority":50},{"id":3,"priority":50}]
    assert [j["id"] for j in PriorityPolicy().order(jobs)]==[2,3,1]
    with pytest.raises(ValueError):PriorityPolicy().order(repeat(jobs[0]))
