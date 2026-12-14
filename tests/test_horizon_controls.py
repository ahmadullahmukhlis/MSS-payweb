import pytest
from pyweb import Database
from pyweb.queue_supervision import Worker,WorkerRegistry
from pyweb.horizon_controls import set_paused
def test_atomic_policy_and_cooperative_pause():
    db=Database("sqlite://");Worker.__table__.create(db.engine)
    reg=WorkerRegistry(db);a="a"*32;b="b"*32;reg.start(a);reg.start(b)
    try:
        with pytest.raises(PermissionError):set_paused(db,1,[a,b],True,lambda u,i,a:i!=b)
        assert all(not r["pause_requested"] for r in reg.listing())
        assert set_paused(db,1,[a,b],True,lambda *a:True)["pause_requested"]
        assert not reg.poll(a)
        set_paused(db,1,[a],False,lambda *a:True)
        assert reg.poll(a) and not reg.poll(b)
    finally:db.engine.dispose()
