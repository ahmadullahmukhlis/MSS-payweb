import pytest
from pyweb.queue_job_priority_policy import PriorityPolicy
def test_priority():
    p=PriorityPolicy()
    assert p.resolve()==50
    assert p.resolve(0)==0
    assert p.resolve(100)==100
    assert p.order([{"priority":1},{"priority":3}])[0]["priority"]==3
    with pytest.raises(ValueError): p.resolve(True)
