from pyweb import queue_worker_capacity_policy as m
import pytest
c={'a':m.WorkerCapacity(4,1),'b':m.WorkerCapacity(3)}
running={'a':1,'b':2}

def test_fleet_total_slots():
    assert m.fleet_total_slots(c,running)==7

def test_fleet_reserved_slots():
    assert m.fleet_reserved_slots(c,running)==1

def test_fleet_usable_slots():
    assert m.fleet_usable_slots(c,running)==6

def test_fleet_running_slots():
    assert m.fleet_running_slots(c,running)==3

def test_fleet_available_workers():
    assert m.fleet_available_workers(c,running)==('a','b')

def test_fleet_worker_reports():
    assert m.fleet_worker_reports(c,running)['a']['available']==2

def test_fleet_round_robin():
    assert m.fleet_round_robin(c,running,2)=={'a':1,'b':1}

def test_fleet_apply_allocation():
    assert m.fleet_apply_allocation(c,running,{'a':2})=={'a':3,'b':2}

def test_fleet_release():
    assert m.fleet_release(c,running,{'b':1})=={'a':1,'b':1}

def test_fleet_round_robin_plan():
    assert m.fleet_round_robin_plan(c,running,5)=={'allocated':{'a':2,'b':1},'running':{'a':3,'b':3},'unallocated':2}

def test_invalid_allocation():
    with pytest.raises(ValueError): m.fleet_apply_allocation(c,running,{'a':3})
