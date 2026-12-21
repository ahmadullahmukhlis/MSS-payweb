from pyweb.queue_worker_capacity_policy import WorkerCapacity

from pyweb.queue_worker_capacity_policy import worker_fleet, fleet_capacity, fleet_allocate, fleet_report, fleet_utilization, fleet_saturated, fleet_overcommit, fleet_reserve, fleet_scale_requirement, fleet_require_capacity

def test_worker_fleet():
    c={'a':WorkerCapacity(3),'b':WorkerCapacity(1)};running={'a':1,'b':0}
    assert worker_fleet(c,running)=={'a':2,'b':1}


def test_fleet_capacity():
    c={'a':WorkerCapacity(3),'b':WorkerCapacity(1)};running={'a':1,'b':0}
    assert fleet_capacity(c,running)==3


def test_fleet_allocate():
    c={'a':WorkerCapacity(3),'b':WorkerCapacity(1)};running={'a':1,'b':0}
    assert fleet_allocate(c,running,2)=={'a':2,'b':0}


def test_fleet_report():
    c={'a':WorkerCapacity(3),'b':WorkerCapacity(1)};running={'a':1,'b':0}
    assert fleet_report(c,running,4)['unallocated']==1


def test_fleet_utilization():
    c={'a':WorkerCapacity(3),'b':WorkerCapacity(1)};running={'a':1,'b':0}
    assert fleet_utilization(c,running)==.25


def test_fleet_saturated():
    c={'a':WorkerCapacity(3),'b':WorkerCapacity(1)};running={'a':1,'b':0}
    assert fleet_saturated(c,running)==()


def test_fleet_overcommit():
    c={'a':WorkerCapacity(3),'b':WorkerCapacity(1)};running={'a':1,'b':0}
    assert fleet_overcommit(c,running)=={'a':0,'b':0}


def test_fleet_reserve():
    c={'a':WorkerCapacity(3),'b':WorkerCapacity(1)};running={'a':1,'b':0}
    assert fleet_reserve(c,{'a':2})['a'].reserved==2


def test_fleet_scale_requirement():
    c={'a':WorkerCapacity(3),'b':WorkerCapacity(1)};running={'a':1,'b':0}
    assert fleet_scale_requirement(c,running,6,slots_per_worker=2)==2


def test_fleet_require_capacity():
    c={'a':WorkerCapacity(3),'b':WorkerCapacity(1)};running={'a':1,'b':0}
    assert fleet_require_capacity(c,running,3)=={'a':2,'b':1}
