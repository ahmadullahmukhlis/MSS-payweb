import pytest
from pyweb.queue_worker_bounded_drain import drain
class Queue:
    def __init__(self,values):self.values=iter(values);self.calls=0
    def once(self):self.calls+=1;return next(self.values)
def test_contract_1():
    assert drain(Queue([False]),clock=lambda:0)=={'iterations':0,'reason':'idle'}

def test_contract_2():
    assert drain(Queue([True,False]),clock=lambda:0)=={'iterations':1,'reason':'idle'}

def test_contract_3():
    assert drain(Queue([True]),max_iterations=1,clock=lambda:0)=={'iterations':1,'reason':'limit'}

def test_contract_4():
    q=Queue([]);assert drain(q,cancelled=lambda:True,clock=lambda:0)['reason']=='cancelled' and q.calls==0

def test_contract_5():
    q=Queue([True]);c=iter([False,True]);assert drain(q,cancelled=lambda:next(c),clock=lambda:0)=={'iterations':1,'reason':'cancelled'}

def test_contract_6():
    times=iter([0,1]);assert drain(Queue([]),max_seconds=1,clock=lambda:next(times))['reason']=='deadline'

def test_contract_7():
    times=iter([2,1])
    with pytest.raises(ValueError):drain(Queue([]),clock=lambda:next(times))

def test_contract_8():
    with pytest.raises(ValueError):drain(Queue([]),clock=lambda:float('nan'))

def test_contract_9():
    with pytest.raises(ValueError):drain(Queue([]),max_seconds=True)

def test_contract_10():
    with pytest.raises(ValueError):drain(Queue([]),cancelled=lambda:1,clock=lambda:0)
