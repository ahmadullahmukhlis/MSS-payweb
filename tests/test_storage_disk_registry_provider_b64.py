import pytest
from itertools import repeat
from pyweb.storage_disk_registry_provider import StorageDisks
def setup():return StorageDisks({'local':1,'archive':2})

def test_contract_1():
    assert setup().names()==('archive','local')

def test_contract_2():
    assert setup().disk()==1

def test_contract_3():
    assert setup().subset(['archive'],default='archive').disk()==2

def test_contract_4():
    assert setup().subset(['local']).names()==('local',)

def test_contract_5():
    with pytest.raises(ValueError):setup().subset(['archive'])

def test_contract_6():
    with pytest.raises(ValueError):setup().subset(['missing'])

def test_contract_7():
    with pytest.raises(ValueError):setup().subset(repeat('local'))

def test_contract_8():
    with pytest.raises(ValueError):setup().subset('local')

def test_contract_9():
    d={'local':1};s=StorageDisks(d);d['local']=2;assert s.disk()==1

def test_contract_10():
    s=setup()
    with pytest.raises(TypeError):s.disks['local']=3
