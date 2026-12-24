import pytest
from pyweb.scheduler_lease_overlap_guard import ExclusiveCallback


class LeaseBackend:
    def __init__(self):
        self.available=True
        self.acquired=[]
        self.released=[]
    def acquire(self,key,ttl):
        self.acquired.append((key,ttl))
        return "owner" if self.available else None
    def release(self,key,token):
        self.released.append((key,token))


def test_custom_namespace_name():
    guard=ExclusiveCallback(LeaseBackend(),"daily",lambda:1,namespace="tenant-a")
    assert guard.lock_report()=={"name":"daily","key":"tenant-a:daily","ttl":300}


def test_clone_ttl_preserves_namespace_and_skip():
    leases=LeaseBackend()
    calls=[]
    guard=ExclusiveCallback(leases,"daily",lambda:1,namespace="tenant-a",on_skip=calls.append)
    clone=guard.with_ttl(10)
    leases.available=False
    assert clone()=={"skipped":"overlap"}
    assert calls==["tenant-a:daily"]
    assert leases.acquired==[("tenant-a:daily",10)]


def test_clone_callback_preserves_scope():
    leases=LeaseBackend()
    clone=ExclusiveCallback(leases,"daily",lambda:1,namespace="tenant-a").with_callback(lambda:2)
    assert clone()==2
    assert leases.released==[("tenant-a:daily","owner")]


def test_clone_name_preserves_scope():
    leases=LeaseBackend()
    clone=ExclusiveCallback(leases,"daily",lambda:1,namespace="tenant-a").with_name("hourly")
    assert clone()==1
    assert leases.acquired==[("tenant-a:hourly",300)]


def test_async_callback_rejected_and_released():
    leases=LeaseBackend()
    async def task():
        return 1
    with pytest.raises(TypeError):
        ExclusiveCallback(leases,"daily",task)()
    assert len(leases.released)==1


def test_async_outcome_callback_rejected():
    leases=LeaseBackend()
    async def task():
        return 1
    with pytest.raises(TypeError):
        ExclusiveCallback(leases,"daily",task).run_with_outcome()
    assert len(leases.released)==1


def test_async_acquisition_rejected_before_callback():
    class Bad(LeaseBackend):
        async def acquire(self,key,ttl):
            return "owner"
    with pytest.raises(TypeError):
        ExclusiveCallback(Bad(),"daily",lambda:pytest.fail("callback ran"))()


def test_async_scoped_callback_rejected():
    leases=LeaseBackend()
    async def task():
        return 1
    guard=ExclusiveCallback(leases,"daily",lambda:0)
    with pytest.raises(TypeError):
        guard.run_in_scope(task)
    assert len(leases.released)==1


def test_outcome_skip_observer():
    leases=LeaseBackend()
    leases.available=False
    calls=[]
    guard=ExclusiveCallback(leases,"daily",lambda:1,on_skip=calls.append)
    assert guard.run_with_outcome()=={"executed":False,"reason":"overlap"}
    assert calls==["scheduler-overlap:daily"]


def test_invalid_backend_rejected():
    with pytest.raises(TypeError):
        ExclusiveCallback(object(),"daily",lambda:1)
