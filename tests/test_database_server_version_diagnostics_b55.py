import pytest
from contextlib import contextmanager
from types import SimpleNamespace
from pyweb.database_server_version_diagnostics import server_version,require_server_version as require
def db(version=(3,40,1),name='sqlite'):
    @contextmanager
    def connect():yield SimpleNamespace(dialect=SimpleNamespace(name=name,driver='driver',server_version_info=version))
    return SimpleNamespace(engine=SimpleNamespace(connect=connect))

def test_contract_1():
    assert server_version(db())=={'dialect':'sqlite','driver':'driver','version':[3,40,1]}

def test_contract_2():
    assert server_version(db(None))['version'] is None

def test_contract_3():
    assert require(db(),(3,40))['version']==[3,40,1]

def test_contract_4():
    assert require(db((3,40)),(3,40,0))['version']==[3,40]

def test_contract_5():
    assert require(db(),(3,),dialect='sqlite')['dialect']=='sqlite'

def test_contract_6():
    with pytest.raises(RuntimeError):require(db(),(4,))

def test_contract_7():
    with pytest.raises(RuntimeError):require(db(None),(3,))

def test_contract_8():
    with pytest.raises(RuntimeError):require(db(),(3,),dialect='postgresql')

def test_contract_9():
    with pytest.raises(ValueError):require(db(),(True,))

def test_contract_10():
    with pytest.raises(ValueError):require(db((3,'x')),(3,))
