from datetime import datetime,timedelta,timezone
import pytest
from pyweb.scheduler_run_key import scheduled_run_keys,scheduled_run_key

def test_run_keys():
    now=datetime(2026,1,1,tzinfo=timezone.utc)
    assert scheduled_run_keys("job",[now,now+timedelta(seconds=1)])[0]==scheduled_run_key("job",now)
    with pytest.raises(ValueError):
        scheduled_run_keys("job",[now,now])
