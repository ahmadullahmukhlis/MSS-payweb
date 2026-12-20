import pytest
from pyweb.queue_job_group_operator_summary import group_summary
G='a'*32
class Q:
    def __init__(self,counts=None):
        self.calls=0;counts={'done':1,'pending':1} if counts is None else counts
        self.data={'id':G,'total':sum(counts.values()),'counts':counts,'complete':False,'has_failures':False,'cancelled':0,'finished':False}
    def group_status(self,g):self.calls+=1;return self.data
def run(q,**kw):return group_summary(q,G,actor=1,authorize=lambda *a:True,**kw)

def test_contract_1():
    assert run(Q())['total']==2 and 'progress' not in run(Q())

def test_contract_2():
    assert run(Q(),include_progress=True)['progress']=={'terminal':1,'remaining':1,'basis_points':5000}

def test_contract_3():
    assert run(Q({'done':1,'failed':1,'cancelled':1}),include_progress=True)['progress']['basis_points']==10000

def test_contract_4():
    assert run(Q({'waiting':2}),include_progress=True)['progress']['remaining']==2

def test_contract_5():
    assert run(Q({}),include_progress=True)['progress']['basis_points']==0

def test_contract_6():
    q=Q();assert group_summary(q,G,actor=1,authorize=lambda *a:False) is None and q.calls==0

def test_contract_7():
    q=Q();q.data=None;assert run(q) is None

def test_contract_8():
    q=Q();run(q)['counts']['done']=99;assert q.data['counts']['done']==1

def test_contract_9():
    q=Q();q.data['total']=3
    with pytest.raises(ValueError):run(q,include_progress=True)

def test_contract_10():
    with pytest.raises(ValueError):run(Q(),include_progress=1)
