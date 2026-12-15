from unittest.mock import Mock
from pyweb.distributed import DistributedScheduler
def test_removed_job():
    scheduler=DistributedScheduler(None)
    scheduler.leases=Mock()
    callback=Mock()
    scheduler.every("job",60,callback)
    assert scheduler.forget("job") is True
    assert scheduler.forget("job") is False
    assert scheduler.tick(now=120)==[]
    scheduler.leases.acquire.assert_not_called()
    callback.assert_not_called()
