import pytest
from pyweb.queue_transactional_event_listener import QueuedListener

def test_listener():
    class Queue:
        def register(self,name,handler):self.handler=handler
        def dispatch(self,name,payload,**kwargs):return name,payload,kwargs
    listener=QueuedListener(Queue(),"orders",lambda payload:payload)
    session=object()
    assert listener.dispatch({"id":1},session=session)==("orders",{"id":1},{"session":session,"delay":0})
    with pytest.raises(ValueError):listener.dispatch({},delay=-1)
