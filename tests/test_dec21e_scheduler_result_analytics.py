from pyweb.scheduler_run_result import RunResult

def test_failed():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    r=RunResult(t,t+timedelta(seconds=2),'success')
    assert not r.failed()

def test_cancelled():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    r=RunResult(t,t+timedelta(seconds=2),'success')
    assert not r.cancelled()

def test_duration_ms():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    r=RunResult(t,t+timedelta(seconds=2),'success')
    assert r.duration_ms()==2000

def test_within_budget():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    r=RunResult(t,t+timedelta(seconds=2),'success')
    assert r.within_budget(2)

def test_overrun_seconds():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    r=RunResult(t,t+timedelta(seconds=2),'success')
    assert r.overrun_seconds(1)==1

def test_overlaps():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    r=RunResult(t,t+timedelta(seconds=2),'success')
    assert r.overlaps(r)

def test_with_outcome():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    r=RunResult(t,t+timedelta(seconds=2),'success')
    assert r.with_outcome('failure').failed()

def test_to_json():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    r=RunResult(t,t+timedelta(seconds=2),'success')
    assert 'success' in r.to_json()

def test_from_json():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    r=RunResult(t,t+timedelta(seconds=2),'success')
    assert RunResult.from_json(r.to_json())==r

def test_gap_seconds():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    r=RunResult(t,t+timedelta(seconds=2),'success')
    assert r.gap_seconds(r)==0
