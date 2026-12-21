import pytest
from datetime import datetime,timedelta,timezone
from pyweb.queue_worker_heartbeat_state import HeartbeatRegistry,WorkerHeartbeat
T=datetime(2026,1,1,tzinfo=timezone.utc)
def row(key="a",at=T):return WorkerHeartbeat(key,at,timedelta(seconds=10))
def registry():
    r=HeartbeatRegistry();r.register(row());return r
def test_register():
    r=HeartbeatRegistry(maximum=1);r.register(row())
    with pytest.raises(OverflowError):r.register(row("b"))
def test_renew():assert registry().renew_worker("a",T+timedelta(seconds=1)).last_seen>T
def test_get():assert registry().get_worker("a")==row()
def test_unregister():
    r=registry();assert not r.unregister("a",expected_last_seen=T+timedelta(seconds=1))
    assert r.unregister("a",expected_last_seen=T)
def test_snapshot():assert registry().snapshot()==(row(),)
def test_report():assert registry().report(T)["alive"]==("a",)
def test_prune():assert registry().prune(T+timedelta(seconds=10))==("a",)
def test_export():assert registry().export()[0]["worker_id"]=="a"
def test_restore():
    r=HeartbeatRegistry();assert r.restore(registry().export())==1 and r.snapshot()==(row(),)
def test_alive():
    with pytest.raises(RuntimeError):registry().require_alive(T,["b"])
