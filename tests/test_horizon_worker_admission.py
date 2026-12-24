import pytest
from pyweb import Database
from pyweb.queue_supervision import Worker
from pyweb.horizon_worker_selection import (
    worker_selection,selection_counts,selection_admission,inspect_worker_admission,
)


def row(identity,state="idle",paused=False,seen=90,expires=120):
    return {"id":identity*32,"state":state,"pause_requested":paused,"last_seen":seen,"expires":expires}


def report(*rows,missing=()):
    return {"workers":list(rows),"missing":[v*32 for v in missing]}


def test_busy_state_is_supported():
    assert selection_counts(report(row("a","busy")))=={"busy":1}


def test_eligible_worker_and_shortfall():
    result=selection_admission(report(row("a")),now=100,minimum=2)
    assert not result["ready"] and result["shortfall"]==1
    assert result["eligible"]==("a"*32,)


def test_paused_and_busy():
    result=selection_admission(report(row("a",paused=True),row("b","busy")),now=100)
    assert result["excluded"]=={"a"*32:"pause_requested","b"*32:"not_idle"}


def test_expiry():
    result=selection_admission(report(row("a",expires=100)),now=100)
    assert result["excluded"]["a"*32]=="expired"


def test_short_lease():
    result=selection_admission(report(row("a",expires=104)),now=100)
    assert result["excluded"]["a"*32]=="short_lease"


def test_heartbeat_age():
    result=selection_admission(report(row("a",seen=50),row("b",seen=101)),now=100)
    assert result["excluded"]=={"a"*32:"old_heartbeat","b"*32:"future_heartbeat"}


def test_missing():
    assert selection_admission(report(missing=("a",)),now=100)["excluded"]=={"a"*32:"missing"}


def test_policy_validation():
    for options in ({"minimum":True},{"minimum_lease":0},{"maximum_heartbeat_age":-1}):
        with pytest.raises(ValueError):selection_admission(report(),now=100,**options)


def test_db_scalar_snapshot_and_authorization():
    db=Database("sqlite://");Worker.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            s.add(Worker(id="a"*32,state="idle",paused=False,started=80,seen=90,expires=120))
        result=inspect_worker_admission(db,1,["a"*32],lambda *a:True,now=100)
        assert result["ready"]
        with pytest.raises(PermissionError):
            worker_selection(db,1,["a"*32],lambda *a:False,now=100)
    finally:db.engine.dispose()


def test_sync_policy_rejects_awaitable():
    db=Database("sqlite://")
    async def authorize(*args):return True
    try:
        with pytest.raises(TypeError):worker_selection(db,1,["a"*32],authorize,now=100)
    finally:db.engine.dispose()
