import pytest
import json
from pyweb import scheduler_lease_overlap_guard as m
class Leases:
    def __init__(self,token="t"):self.token=token;self.released=[]
    def acquire(self,key,ttl):return self.token
    def release(self,key,token):self.released.append((key,token))
def guard(token="t"):return m.ExclusiveCallback(Leases(token),"job",lambda:42)

def test_lock_name():
    assert guard().lock_name()=="job"

def test_lock_report():
    assert guard().lock_report()["ttl"]==300

def test_with_ttl():
    assert guard().with_ttl(15).ttl==15

def test_with_callback():
    assert guard().with_callback(lambda:9)()==9

def test_with_name():
    assert guard().with_name("other").key=="scheduler-overlap:other"

def test_run_with_outcome():
    g=guard();assert g.run_with_outcome()=={"executed":True,"result":42} and len(g.leases.released)==1

def test_run_required():
    with pytest.raises(RuntimeError):
        guard(None).run_required()

def test_run_observed():
    seen=[];guard(None).run_observed(seen.append);assert seen==[{"name":"job","executed":False}]

def test_lease_scope():
    g=guard()
    with pytest.raises(ValueError):
        with g.lease_scope():raise ValueError("test")
    assert len(g.leases.released)==1

def test_run_in_scope():
    assert guard().run_in_scope(lambda x:x+1,2)==3
