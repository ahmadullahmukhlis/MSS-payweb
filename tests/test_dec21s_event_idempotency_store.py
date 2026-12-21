import pytest
from pyweb.event_idempotency_store import EventIdempotencyStore as S
def store():
    s=S(3);s.record("a","1");s.record("b","2");return s
def test_capacity(): assert store().capacity()==3
def test_consumers(): assert store().consumers()==("a","b")
def test_checkpoint(): assert store().checkpoint()=={"capacity":3,"entries":[["a","1"],["b","2"]]}
def test_from_checkpoint():
    assert S.from_checkpoint(store().checkpoint()).contains("a","1")
    with pytest.raises(ValueError): S.from_checkpoint({"capacity":3,"entries":[["a","1"],["a","1"]]})
def test_restore():
    s=S(3);s.restore(store().checkpoint());assert len(s)==2
    with pytest.raises(ValueError): s.restore(S(2).checkpoint())
def test_clone():
    s=store();s.clone().clear();assert len(s)==2
def test_report(): assert store().consumer_report()=={"a":1,"b":1}
def test_oldest(): assert store().oldest()==("a","1")
def test_newest(): assert store().newest()==("b","2")
def test_merge():
    s=store();other=S(3);other.record("c","3")
    assert s.merge_checkpoint(other.checkpoint())==1
    other.record("d","4")
    with pytest.raises(ValueError): s.merge_checkpoint(other.checkpoint())
    assert not s.contains("d","4")
