from pyweb import storage_disk_capacity_probe as m
import pytest
rows={'a':{'total':100,'used':20,'free':80,'ready':True},'b':{'total':100,'used':50,'free':50,'ready':True}}
objects={'x':30,'y':20}
plan={'x':'a','y':'b'}

def test_capacity_validate_plan():
    assert m.capacity_validate_plan(rows,objects,plan)['a']['free']==50

def test_capacity_plan_bytes():
    assert m.capacity_plan_bytes(objects,plan)=={'a':30,'b':20}

def test_capacity_plan_objects():
    assert m.capacity_plan_objects(objects,plan)=={'a':('x',),'b':('y',)}

def test_capacity_plan_report():
    assert m.capacity_plan_report(rows,objects,plan)['objects']==2

def test_capacity_verified_write_plan():
    assert set(m.capacity_verified_write_plan(rows,objects))==set(objects)

def test_capacity_ready_disks():
    assert m.capacity_ready_disks(rows)==('a','b')

def test_capacity_fleet_usable():
    assert m.capacity_fleet_usable(rows,reserve=10)==110

def test_capacity_plan_minimum_free():
    assert m.capacity_plan_minimum_free(rows,objects,plan)==30

def test_capacity_require_disk_set():
    assert m.capacity_require_disk_set(rows,['a'])==('a',)

def test_capacity_plan_delta():
    assert m.capacity_plan_delta(rows,objects,plan)['a']['used']==30

def test_overcommit():
    with pytest.raises(OSError): m.capacity_validate_plan(rows,{'x':60,'y':30},{'x':'a','y':'a'})
