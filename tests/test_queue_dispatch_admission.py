import pytest
from pyweb.queue_dispatch_admission import AdmissionQueue

def test_admission():
    class Queue:
        def dispatch(self,name,payload,**kw):return name,payload,kw
    q=AdmissionQueue(Queue(),lambda actor,name,payload:actor=="admin",max_payload_bytes=20)
    assert q.dispatch("admin","job",{"id":1})[1]=={"id":1}
    with pytest.raises(PermissionError):q.dispatch("guest","job")
    with pytest.raises(ValueError):q.dispatch("admin","job","x"*30)
