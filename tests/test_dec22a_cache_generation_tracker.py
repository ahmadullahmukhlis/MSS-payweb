import pytest
from pyweb.database import Database
from pyweb.cache_generation_tracker import *
@pytest.fixture
def tracker():
    db=Database("sqlite://");CacheGenerationRow.__table__.create(db.engine)
    try:yield SQLGenerationTracker(db)
    finally:db.engine.dispose()
def test_ensure(tracker):
    with tracker.db.transaction() as s:tracker.ensure(s,"a")
    assert tracker.current("a")==0
def test_current(tracker):assert tracker.current("missing")==0
def test_many(tracker):assert tracker.current_many(["a","b"])=={"a":0,"b":0}
def test_advance(tracker):assert tracker.advance("a")==1 and tracker.advance("a")==2
def test_compare(tracker):
    assert tracker.advance_if_current("a",0)==1
    assert tracker.advance_if_current("a",0) is None
def test_all(tracker):
    tracker.advance("b");assert tracker.advance_if_all_current({"a":0,"b":0}) is None
    assert tracker.current("a")==0
def test_matches(tracker):assert tracker.matches("a",0)
def test_changed(tracker):tracker.advance("a");assert tracker.changed({"a":0,"b":0})==("a",)
def test_key(tracker):
    before=tracker.versioned_key("a","x");tracker.advance("a");assert tracker.versioned_key("a","x")!=before
def test_authorize(tracker):
    with pytest.raises(PermissionError):tracker.authorized_advance("a",actor=None,authorize=lambda *_:True)
