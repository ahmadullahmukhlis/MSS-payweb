import pytest
from types import SimpleNamespace
from pyweb.database_pool_observability import pool_snapshot,pool_ready
class Pool:
    def size(self):return 5
    def checkedin(self):return 2
    def checkedout(self):return 3
    def overflow(self):return 0
def db(pool=None):return SimpleNamespace(engine=SimpleNamespace(pool=Pool() if pool is None else pool))

def test_contract_1():
    assert pool_snapshot(db())=={'type':'Pool','size':5,'checkedin':2,'checkedout':3,'overflow':0}

def test_contract_2():
    assert pool_snapshot(db(),include_utilization=True)['utilization_basis_points']==6000

def test_contract_3():
    assert pool_ready(db(),max_checkedout=3)

def test_contract_4():
    assert not pool_ready(db(),max_checkedout=2)

def test_contract_5():
    assert not pool_ready(db(object()),max_checkedout=3)

def test_contract_6():
    assert pool_snapshot(db(object()),include_utilization=True)['utilization_basis_points'] is None

def test_contract_7():
    class Overflow(Pool):
        def checkedout(self):return 6
    assert pool_snapshot(db(Overflow()),include_utilization=True)['utilization_basis_points']==12000

def test_contract_8():
    class Zero(Pool):
        def size(self):return 0
    assert pool_snapshot(db(Zero()),include_utilization=True)['utilization_basis_points'] is None

def test_contract_9():
    with pytest.raises(ValueError):pool_ready(db(),max_checkedout=True)

def test_contract_10():
    with pytest.raises(ValueError):pool_snapshot(db(),include_utilization=1)
