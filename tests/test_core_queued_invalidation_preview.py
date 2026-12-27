import pytest
from pyweb.cache_queued_invalidation import QueuedInvalidation
class Queue:
    handlers={}
    context_handlers={}
def service():
    q=object.__new__(QueuedInvalidation)
    q.queue=Queue();q.job_name="cache.invalidate";q.handler=q._handle;q.caches={"main":object()}
    return q
def test_preview():
    assert service().preview("main",["a","a"],actor=1,authorize=lambda *a:True)=={"cache":"main","keys":["a"]}
def test_denied():
    with pytest.raises(PermissionError):service().preview("main",["a"],actor=1,authorize=lambda *a:False)
def test_unknown():
    with pytest.raises(ValueError):service().preview("bad",["a"],actor=1,authorize=lambda *a:True)
def test_payload():
    with pytest.raises(ValueError):service().validate_payload({"cache":"main","keys":"a"})
def test_inventory():
    assert service().inventory()=={"job_name":"cache.invalidate","registered":False,"caches":("main",)}
