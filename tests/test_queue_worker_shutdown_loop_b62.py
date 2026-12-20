import pytest
from pyweb.queue_worker_shutdown_loop import work_until
class Q:
    def __init__(self,result=True):self.calls=0;self.result=result
    def once(self):self.calls+=1;return self.result

def test_contract_1():
    q=Q();assert work_until(q,lambda:q.calls>=3)==3

def test_contract_2():
    q=Q();assert work_until(q,lambda:True)==0 and q.calls==0

def test_contract_3():
    q=Q();assert work_until(q,lambda:False,max_iterations=2)==2 and q.calls==2

def test_contract_4():
    q=Q(False);seen=[];assert work_until(q,lambda:False,max_polls=3,pause=seen.append)==0 and seen==[1,1]

def test_contract_5():
    q=Q();assert work_until(q,lambda:False,max_polls=2)==2

def test_contract_6():
    q=Q(False);seen=[];work_until(q,lambda:q.calls>=1,pause=seen.append);assert seen==[]

def test_contract_7():
    with pytest.raises(ValueError):work_until(Q(),lambda:True,idle_seconds=True)

def test_contract_8():
    with pytest.raises(ValueError):work_until(Q(),lambda:True,idle_seconds=float('nan'))

def test_contract_9():
    with pytest.raises(ValueError):work_until(Q(),lambda:True,max_polls=0)

def test_contract_10():
    with pytest.raises(ValueError):work_until(Q(),lambda:True,pause=None)
