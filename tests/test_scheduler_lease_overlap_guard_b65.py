import pytest
from pyweb.scheduler_lease_overlap_guard import ExclusiveCallback
class Lease:
    def __init__(self,token='owner'):self.token=token;self.calls=[];self.released=[]
    def acquire(self,k,t):self.calls.append((k,t));return self.token
    def release(self,k,t):self.released.append((k,t))

def test_contract_1():
    l=Lease();assert ExclusiveCallback(l,'daily',lambda:7)()==7 and l.released==[('scheduler-overlap:daily','owner')]

def test_contract_2():
    l=Lease();ExclusiveCallback(l,'daily',lambda:None,namespace='tenant',ttl=7)();assert l.calls==[('tenant:daily',7)]

def test_contract_3():
    l=Lease(None);seen=[];assert ExclusiveCallback(l,'daily',lambda:pytest.fail('ran'),on_skip=seen.append)()=={'skipped':'overlap'} and seen==['scheduler-overlap:daily']

def test_contract_4():
    l=Lease(None);ExclusiveCallback(l,'daily',lambda:None)();assert not l.released

def test_contract_5():
    l=Lease();seen=[];ExclusiveCallback(l,'daily',lambda:None,on_skip=seen.append)();assert not seen

def test_contract_6():
    l=Lease()
    def fail():raise RuntimeError('task')
    with pytest.raises(RuntimeError):ExclusiveCallback(l,'daily',fail)()
    assert l.released

def test_contract_7():
    with pytest.raises(ValueError):ExclusiveCallback(Lease(),'a:b',lambda:None)

def test_contract_8():
    with pytest.raises(ValueError):ExclusiveCallback(Lease(),'a',lambda:None,namespace='a:b')

def test_contract_9():
    with pytest.raises(ValueError):ExclusiveCallback(Lease(),'a',lambda:None,ttl=True)

def test_contract_10():
    with pytest.raises(ValueError):ExclusiveCallback(Lease(),'a',lambda:None,on_skip=1)
