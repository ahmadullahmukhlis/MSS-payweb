import pytest
from pyweb.event_idempotency_store import EventIdempotencyStore

def test_store():
    s=EventIdempotencyStore(2)
    assert s.record("a","1")
    assert not s.record("a","1")
    assert s.record("b","1")
    assert s.record("a","2") and not s.contains("a","1")
    assert s.forget("b","1") and len(s)==1
    with pytest.raises(ValueError): s.record("","1")
