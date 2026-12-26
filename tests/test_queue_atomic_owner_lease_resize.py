import pytest
from pyweb.queue_worker_capacity_policy import WorkerCapacity,owner_capacity_pool,owner_capacity_acquire,owner_capacity_resize,owner_capacity_compare_resize,owner_capacity_usage,owner_capacity_release

def test_resize_and_cas():
    state=owner_capacity_pool(WorkerCapacity(5,reserved=1))
    a=owner_capacity_acquire(state,"a",1)
    b=owner_capacity_acquire(state,"b",2)
    assert owner_capacity_resize(state,"a",a,2)
    assert not owner_capacity_resize(state,"a",a,3)
    assert not owner_capacity_compare_resize(state,"a",a,1,1)
    assert owner_capacity_compare_resize(state,"a",a,2,1)
    assert owner_capacity_usage(state,"a")==1
    with pytest.raises(PermissionError):owner_capacity_resize(state,"a",b,1)
    assert owner_capacity_release(state,"a",a)
    assert state["pool"].available()==2
