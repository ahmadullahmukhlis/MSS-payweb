import pytest
from pyweb.queue_worker_capacity_policy import WorkerCapacity

def test_utilization():
    capacity=WorkerCapacity(10,2)
    assert capacity.utilization(4)==0.5
    assert capacity.saturated(8)
    assert WorkerCapacity(2,2).utilization(0) is None
    with pytest.raises(ValueError):capacity.utilization(-1)
