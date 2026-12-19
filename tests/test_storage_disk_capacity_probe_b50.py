import pytest
from types import SimpleNamespace
from pyweb.storage_disk_capacity_probe import capacity
D=SimpleNamespace(root='/disk')
def run(**kw):return capacity(D,usage=lambda p:(100,60,30),**kw)

def test_default():
    assert run()=={'total':100,'used':60,'free':30,'ready':True}

def test_reserve_exact():
    assert run(minimum_free_bytes=30)['ready']

def test_reserve_fail():
    assert not run(minimum_free_bytes=31)['ready']

def test_utilization_exact():
    assert run(maximum_used_basis_points=6000)['ready']

def test_utilization_fail():
    assert not run(maximum_used_basis_points=5999)['ready']

def test_both():
    assert not run(minimum_free_bytes=31,maximum_used_basis_points=10000)['ready']

def test_empty():
    assert not capacity(D,usage=lambda p:(0,0,0),maximum_used_basis_points=10000)['ready']

def test_invalid_reading():
    with pytest.raises(ValueError):capacity(D,usage=lambda p:(10,9,9))

def test_boolean_threshold():
    with pytest.raises(ValueError):run(minimum_free_bytes=True)

def test_invalid_utilization():
    with pytest.raises(ValueError):run(maximum_used_basis_points=10001)
