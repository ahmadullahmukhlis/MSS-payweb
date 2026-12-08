import pytest
from pyweb.queue_test_dispatch_recorder import RecordingQueue

def test_record():
    q=RecordingQueue()
    q.register("mail",lambda p:None)
    assert q.dispatch("mail",{"id":1},delay=10)==1
    assert q.assert_dispatched("mail")==[("mail",{"id":1},10)]
    with pytest.raises(ValueError):q.dispatch("mail",session=object())
