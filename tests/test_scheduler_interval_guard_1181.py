import pytest
from pyweb.distributed import DistributedScheduler

def test_scheduler_registration_validation():
    scheduler=DistributedScheduler(None)
    for interval in (True,0,1.5,43201):
        with pytest.raises(ValueError):scheduler.every("job",interval,lambda:None)
    with pytest.raises(ValueError):scheduler.every("job",60,None)
    assert not scheduler.jobs
    scheduler.every("job",60,lambda:None)
    assert "job" in scheduler.jobs
