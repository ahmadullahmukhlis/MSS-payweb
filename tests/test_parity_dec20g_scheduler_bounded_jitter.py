from datetime import datetime,timedelta,timezone
from pyweb.scheduler_bounded_jitter import jitter_before

def test_deadline_jitter():
    now=datetime(2026,1,1,tzinfo=timezone.utc)
    end=now+timedelta(seconds=3)
    assert now<=jitter_before("job",now,end,60)<=end
    assert jitter_before("job",now,now,60)==now
