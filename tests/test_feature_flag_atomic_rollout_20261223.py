
import pytest
from pyweb.database import Database
from pyweb.advanced import Flags, Flag

@pytest.fixture
def flags():
    db=Database("sqlite://")
    Flag.__table__.create(db.engine)
    try:
        yield Flags(db)
    finally:
        db.dispose()

def test_transitions(flags):
    assert flags.state("a") is None
    assert flags.set_if_missing("a",False)
    assert not flags.set_if_missing("a",True)
    assert flags.defined_snapshot(["a","b"]) == {"a":False,"b":None}
    assert flags.missing_names(["a","b"]) == ("b",)
    assert flags.toggle_existing("a") is True
    assert flags.require_active("a")
    assert flags.toggle_existing("a") is False
    with pytest.raises(PermissionError):
        flags.require_active("a")
    with pytest.raises(KeyError):
        flags.toggle_existing("missing")

def test_page_and_rollout(flags):
    flags.set_many({"a":True,"b":False})
    assert flags.page_after(limit=1) == {"items":{"a":True},"next_cursor":"a"}
    assert flags.page_after(after="a")["items"] == {"b":False}
    assert 0 <= flags.rollout_bucket("a","user") < 10000
    assert flags.rollout_bucket("a","user") == flags.rollout_bucket("a","user")
    assert flags.active_for("a","user")
    assert not flags.active_for("a","user",basis_points=0)
    assert flags.rollout_snapshot(["a","b"],"user") == {"a":True,"b":False}
