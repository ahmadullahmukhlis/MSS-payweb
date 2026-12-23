from pyweb.webhook_queue_dispatch import *
class Queue:
    def __init__(self): self.jobs=[]
    def register(self,name,handler): self.handler=handler
    def dispatch(self,name,payload,**kw): self.jobs.append((name,payload));return len(self.jobs)
def jobs(): return WebhookJobs(Queue(),{"stripe":lambda i,p:(i,p)})

def test_sources():
    assert jobs().sources()==("stripe",)

def test_supports():
    assert jobs().supports("stripe")

def test_prepare_envelope():
    assert jobs().prepare_envelope("stripe","e",{"a":1})=={"source":"stripe","event_id":"e","payload":{"a":1}}

def test_validate_envelope():
    assert jobs().validate_envelope({"source":"stripe","event_id":"e","payload":1})["payload"]==1

def test_consume_checked():
    assert jobs().consume_checked({"source":"stripe","event_id":"e","payload":1})==("e",1)

def test_enqueue_checked():
    assert jobs().enqueue_checked("stripe","e",1)==1

def test_prepare_batch():
    assert len(jobs().prepare_batch([{"source":"stripe","event_id":"e","payload":1}]))==1

def test_enqueue_batch():
    assert jobs().enqueue_batch([{"source":"stripe","event_id":"e","payload":1}])==(1,)

def test_enqueue_authorized():
    assert jobs().enqueue_authorized("stripe","e",1,actor="u",authorize=lambda *a:True)==1

def test_envelope_digest():
    assert len(jobs().envelope_digest({"source":"stripe","event_id":"e","payload":1}))==64
