import pytest
from pyweb.queue_deadline_handlers import DeadlineHandler

def test_deadline():
    calls=[]
    handler=DeadlineHandler(lambda data:calls.append(data),clock=lambda:10)
    assert handler({"expires_at":10,"data":1})=={"skipped":"expired"}
    handler({"expires_at":11,"data":2})
    assert calls==[2]
    with pytest.raises(ValueError): handler({"expires_at":float("nan"),"data":3})
