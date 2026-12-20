import pytest
from pyweb.queue_worker_capacity_policy import WorkerCapacity
def test_capacity():
    p=WorkerCapacity(8,2)
    assert p.available(3)==3
    assert p.can_accept(5)
    assert not p.can_accept(6)
    assert p.allocation(3,8)==3
    assert p.allocation(3,1)==1
    with pytest.raises(ValueError): WorkerCapacity(2,3)
