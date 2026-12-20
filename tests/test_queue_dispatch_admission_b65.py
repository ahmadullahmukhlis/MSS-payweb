import pytest
from pyweb.queue_dispatch_admission import AdmissionQueue
class Q:
    def __init__(self):self.calls=[]
    def dispatch(self,name,payload,**kw):self.calls.append((name,payload,kw));return 1
def setup(**kw):
    q=Q();return q,AdmissionQueue(q,lambda *a:True,**kw)

def test_contract_1():
    q,a=setup(max_delay=0);assert a.dispatch('u','job')==1

def test_contract_2():
    q,a=setup(max_delay=2);assert a.dispatch('u','job',delay=2)==1 and q.calls[0][2]['delay']==2

def test_contract_3():
    q,a=setup(max_delay=2)
    with pytest.raises(ValueError):a.dispatch('u','job',delay=3)
    assert not q.calls

def test_contract_4():
    q=Q();a=AdmissionQueue(q,lambda u,n,p:isinstance(p,list),authorize_snapshot=True);assert a.dispatch('u','job',(1,2))==1

def test_contract_5():
    q=Q()
    def mutate(u,n,p):p['x']=2;return True
    a=AdmissionQueue(q,mutate,authorize_snapshot=True);a.dispatch('u','job',{'x':1});assert q.calls[0][1]=={'x':1}

def test_contract_6():
    q=Q();a=AdmissionQueue(q,lambda *a:1,authorize_snapshot=True)
    with pytest.raises(PermissionError):a.dispatch('u','job')
    assert not q.calls

def test_contract_7():
    q,a=setup(authorize_snapshot=True)
    with pytest.raises(ValueError):a.dispatch('u','job',float('inf'))

def test_contract_8():
    q,a=setup(max_payload_bytes=2,authorize_snapshot=True);assert a.dispatch('u','job',{})==1

def test_contract_9():
    q,a=setup()
    with pytest.raises(ValueError):a.dispatch('u','job'+chr(10))

def test_contract_10():
    with pytest.raises(ValueError):setup(authorize_snapshot=1)
