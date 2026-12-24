import pytest
from pyweb.notification_queue_adapter import NotificationJobs

class Queue:
    def __init__(self):self.handlers={};self.sent=[]
    def register(self,name,handler):self.handlers[name]=handler
    def dispatch(self,name,payload,**options):
        self.sent.append((name,payload,options))
        return len(self.sent)

def test_dispatch_and_worker_validate_same_contract():
    queue=Queue()
    delivered=[]
    jobs=NotificationJobs(queue,{"mail":lambda *args:delivered.append(args)})
    for recipient,message in (("",{}),("user\n",{}),("user",{1:"x"}),
        ("user",{"x":(1,2)}),("user",{"x":"a"*32769})):
        with pytest.raises(ValueError):jobs.dispatch("mail","one",recipient,message)
        with pytest.raises(ValueError):jobs.deliver({"channel":"mail","delivery_id":"one","recipient":recipient,"message":message})
    assert queue.sent==[] and delivered==[]
    message={"nested":[1,None]}
    assert jobs.dispatch("mail","one","user",message)==1
    message["nested"][0]=2
    jobs.deliver(queue.sent[0][1])
    assert delivered==[("one","user",{"nested":[1,None]})]

def test_async_channel_cannot_be_silently_acknowledged():
    queue=Queue()
    async def channel(*args):return True
    jobs=NotificationJobs(queue,{"mail":channel})
    with pytest.raises(TypeError):
        jobs.deliver({"channel":"mail","delivery_id":"one","recipient":"user","message":{}})

def test_worker_rejects_invalid_envelope():
    jobs=NotificationJobs(Queue(),{"mail":lambda *args:True})
    with pytest.raises(ValueError):jobs.deliver({"channel":"mail","delivery_id":"one","recipient":"user","message":{},"extra":True})
