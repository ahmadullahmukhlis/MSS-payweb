from datetime import datetime,timedelta,timezone
from pyweb.scheduler_interval_alignment import previous_aligned_run

def test_previous_slot():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    step=timedelta(minutes=5)
    assert previous_aligned_run(start,start,step) is None
    assert previous_aligned_run(start,start+step,step)==start
    assert previous_aligned_run(start,start+step,step,inclusive=True)==start+step
