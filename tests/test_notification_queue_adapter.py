import pytest
from pyweb.notification_queue_adapter import NotificationJobs

def test_dispatch():
    class Q:
        def register(self,name,fn):self.fn=fn
        def dispatch(self,name,payload,**kw):return self.fn(payload)
    jobs=NotificationJobs(Q(),{"mail":lambda id,user,msg:(id,user,msg)})
    assert jobs.dispatch("mail","1","u","hello")==("1","u","hello")
    with pytest.raises(ValueError):jobs.dispatch("sms","1","u","hello")
