import pytest
from pyweb.queue_dispatch_admission import AdmissionQueue
from pyweb.queue_named_delay_policy import JobDelay,ScheduledAdmission
class Queue:
    def dispatch(self,name,payload,**kw): return name,payload,kw
def run(allow=True,**kw):
    return ScheduledAdmission(AdmissionQueue(Queue(),lambda *a:allow,**kw),{'mail':JobDelay(5,10)})

def test_allowed_delay():
    assert run().dispatch('actor','mail',delay=7)[2]['delay']==7

def test_minimum():
    assert run().dispatch('actor','mail',delay=5)[2]['delay']==5

def test_maximum():
    assert run().dispatch('actor','mail',delay=10)[2]['delay']==10

def test_too_early():
    with pytest.raises(ValueError): run().dispatch('actor','mail',delay=4)

def test_too_late():
    with pytest.raises(ValueError): run().dispatch('actor','mail',delay=11)

def test_unknown_handler():
    with pytest.raises(PermissionError): run().dispatch('actor','other',delay=7)

def test_actor_denied():
    with pytest.raises(PermissionError): run(False).dispatch('actor','mail',delay=7)

def test_payload_budget():
    with pytest.raises(ValueError): run(max_payload_bytes=1).dispatch('actor','mail',{'a':1},delay=7)

def test_session_forwarded():
    s=object()
    assert run().dispatch('actor','mail',delay=7,session=s)[2]['session'] is s

def test_boolean_delay():
    with pytest.raises(ValueError): run().dispatch('actor','mail',delay=True)
