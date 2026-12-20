import pytest
from pyweb.notification_queue_adapter import NotificationJobs
class Q:
    def register(self,n,h):self.handler=h
    def dispatch(self,n,p,**kw):return p,kw
def jobs():return NotificationJobs(Q(),{'mail':lambda *a:a})
A=('mail','delivery-1','u','hello')

def test_dispatch():
    assert jobs().dispatch(*A)[0]['delivery_id']=='delivery-1'

def test_deliver():
    j=jobs();assert j.deliver(j.dispatch(*A)[0])==A[1:]

def test_delay():
    assert jobs().dispatch(*A,delay=5)[1]['delay']==5

def test_session():
    s=object();assert jobs().dispatch(*A,session=s)[1]['session'] is s

def test_unknown():
    with pytest.raises(ValueError):jobs().dispatch('sms',*A[1:])

def test_bad_id():
    with pytest.raises(ValueError):jobs().dispatch('mail','a b','u','hello')

def test_bool_delay():
    with pytest.raises(ValueError):jobs().dispatch(*A,delay=True)

def test_bad_registry():
    with pytest.raises(ValueError):NotificationJobs(Q(),{'bad key':lambda *a:None})

def test_malformed_payload():
    with pytest.raises(ValueError):jobs().deliver({'channel':'mail'})

def test_invalid_delivery_id():
    j=jobs();p=j.dispatch(*A)[0];p['delivery_id']='';
    with pytest.raises(ValueError):j.deliver(p)
