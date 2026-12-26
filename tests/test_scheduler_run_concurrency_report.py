from datetime import datetime,timezone,timedelta
from pyweb.scheduler_run_result import RunResult,run_concurrency_report

def test_concurrency():
    base=datetime(2026,1,1,tzinfo=timezone.utc)
    def run(a,b):return RunResult(base+timedelta(seconds=a),base+timedelta(seconds=b),"success")
    assert run_concurrency_report([run(0,5),run(2,7),run(7,9),run(8,8)])=={
        "runs":4,"peak":2,"busy_seconds":9,"overlap_seconds":3,"work_seconds":12}
    assert run_concurrency_report([])["peak"]==0
