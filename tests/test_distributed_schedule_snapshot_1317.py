from unittest.mock import Mock
from pyweb.distributed import DistributedScheduler

def test_schedule_callback_can_remove_another_job(monkeypatch):
    scheduler=DistributedScheduler(None)
    scheduler.leases=Mock()
    scheduler.leases.acquire.return_value="owner"
    monkeypatch.setattr("pyweb.distributed.run_scheduled",lambda service,callback:callback())
    scheduler.every("first",60,lambda:scheduler.forget("second"))
    second=Mock()
    scheduler.every("second",60,second)
    assert scheduler.tick(120)==["first"]
    second.assert_not_called()
