from pyweb import queue_job_dispatch_contract as m
import pytest
class Q:
    handlers={'job':lambda:None}
    def __init__(self): self.calls=[]
    def dispatch(self,name,payload,session=None): self.calls.append((name,payload,session));return len(self.calls)


def test_prepare_payload():
    assert m.prepare_payload({'x':(1,2)})=={'x':[1,2]}

def test_payload_size():
    assert m.payload_size({'x':1})==7

def test_payload_digest():
    assert m.payload_digest({'x':1,'y':2})==m.payload_digest({'y':2,'x':1})

def test_prepare_dispatch():
    assert m.prepare_dispatch(Q(),'job',1)=={'name':'job','payload':1}

def test_prepare_dispatch_batch():
    assert len(m.prepare_dispatch_batch(Q(),[{'name':'job','payload':1}]))==1

def test_dispatch_batch_checked():
    assert _batch()==(1,)

def test_dispatch_authorized_checked():
    assert m.dispatch_authorized_checked(Q(),'job',1,actor='a',authorize=lambda *a:True)==1

def test_dispatch_payload_contract():
    assert m.dispatch_payload_contract({'id':1},required=['id'])=={'id':1}

def test_dispatch_contract_checked():
    assert m.dispatch_contract_checked(Q(),'job',{'id':1},required=['id'])==1

def test_dispatch_batch_report():
    assert m.dispatch_batch_report(Q(),[{'name':'job','payload':1}])['bytes']==1

def _batch():
    class Session:
        def in_transaction(self): return True
    return m.dispatch_batch_checked(Q(),[{'name':'job','payload':1}],session=Session())
def test_batch_preflight():
    q=Q()
    class Session:
        def in_transaction(self): return True
    with pytest.raises(ValueError): m.dispatch_batch_checked(q,[{'name':'job','payload':1},{'name':'unknown','payload':2}],session=Session())
    assert not q.calls
