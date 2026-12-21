import pytest
from contextlib import contextmanager
from pyweb.database_transaction_rollback_hooks import CompensationPlan as P,compensation_transaction,run_compensated
class DB:
    @contextmanager
    def transaction(self): yield "session"
def test_add(): assert P().add("a",lambda:None)=="a"
def test_many():
    p=P()
    with pytest.raises(ValueError): p.add_many([("a",lambda:1),("a",lambda:2)])
    assert p.order()==()
def test_remove():
    p=P();p.add("a",lambda:None);assert p.remove("a")
def test_order():
    p=P();p.add_many([("a",lambda:None),("b",lambda:None)]);assert p.order()==("b","a")
def test_remaining(): assert P(2).remaining()==2
def test_call():
    p=P();calls=[];p.add_call("a",calls.append,1);p.compensate();assert calls==[1]
def test_dismiss():
    p=P();p.dismiss()
    with pytest.raises(RuntimeError): p.add("a",lambda:None)
def test_compensate():
    p=P();calls=[];p.add_call("a",calls.append,1);p.add_call("b",calls.append,2)
    assert p.compensate()==("b","a") and calls==[2,1]
def test_transaction():
    calls=[]
    with pytest.raises(ValueError):
        with compensation_transaction(DB()) as (_,p):
            p.add_call("a",calls.append,1);raise ValueError
    assert calls==[1]
def test_run():
    calls=[]
    def work(s,p): p.add_call("a",calls.append,s);return 42
    assert run_compensated(DB(),work)==42 and calls==[]
