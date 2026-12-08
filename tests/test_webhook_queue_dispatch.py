import pytest
from pyweb.webhook_queue_dispatch import WebhookJobs

def test_dispatch():
    class Q:
        def register(self,name,fn):self.fn=fn
        def dispatch(self,name,payload,**kw):return self.fn(payload)
    jobs=WebhookJobs(Q(),{"stripe":lambda id,payload:(id,payload)})
    assert jobs.enqueue_verified("stripe","evt1",{"ok":True})==("evt1",{"ok":True})
    with pytest.raises(ValueError):jobs.enqueue_verified("unknown","evt1",{})
