import pytest
from contextlib import contextmanager
from types import SimpleNamespace
from pyweb.database import Database
from pyweb.database_sqlite_integrity_check import quick_check
def fake(rows,name='sqlite'):
    calls=[]
    @contextmanager
    def connect():
        def scalars(stmt):calls.append(str(stmt));return iter(rows)
        yield SimpleNamespace(scalars=scalars)
    return SimpleNamespace(engine=SimpleNamespace(dialect=SimpleNamespace(name=name),connect=connect),calls=calls)

def test_contract_1():
    d=Database('sqlite://');assert quick_check(d)=={'healthy':True,'reported_errors':0};d.engine.dispose()

def test_contract_2():
    d=fake(['ok']);assert quick_check(d,full=True)['healthy'] and d.calls==['PRAGMA integrity_check(10)']

def test_contract_3():
    d=fake(['ok']);assert quick_check(d,max_errors=3)['healthy'] and d.calls==['PRAGMA quick_check(3)']

def test_contract_4():
    assert quick_check(fake(['problem']))=={'healthy':False,'reported_errors':1}

def test_contract_5():
    assert quick_check(fake(['a','b']),include_details=True)['details']==['a','b']

def test_contract_6():
    assert quick_check(fake(['ok']),include_details=True)['details']==[]

def test_contract_7():
    assert len(quick_check(fake(['x'*2000]),include_details=True)['details'][0])==1024

def test_contract_8():
    with pytest.raises(ValueError):quick_check(fake([],name='postgresql'))

def test_contract_9():
    with pytest.raises(ValueError):quick_check(fake([]),max_errors=True)

def test_contract_10():
    with pytest.raises(ValueError):quick_check(fake([]),full=1)
