from datetime import datetime,timedelta,timezone
from pyweb.scheduler_run_key import run_identity,run_identity_due_plan

def test_whole_second_precedes_fraction():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    a=run_identity("whole",start)
    b=run_identity("fraction",start+timedelta(microseconds=1))
    report=run_identity_due_plan([b,a],[],start+timedelta(seconds=1),maximum=1)
    assert report["dispatch"]==(a,)
    assert report["remaining"]==1
