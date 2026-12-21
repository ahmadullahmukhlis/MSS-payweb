from pyweb.queue_execution_window import ExecutionWindow

def test_duration():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);w=ExecutionWindow(t,t+timedelta(seconds=10))
    assert w.duration()==timedelta(seconds=10)

def test_wait_seconds():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);w=ExecutionWindow(t,t+timedelta(seconds=10))
    assert w.wait_seconds(t-timedelta(seconds=3))==3

def test_ready():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);w=ExecutionWindow(t,t+timedelta(seconds=10))
    assert w.ready(t)

def test_expired():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);w=ExecutionWindow(t,t+timedelta(seconds=10))
    assert w.expired(w.deadline)

def test_fits():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);w=ExecutionWindow(t,t+timedelta(seconds=10))
    assert w.fits(t,timedelta(seconds=10))

def test_shift():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);w=ExecutionWindow(t,t+timedelta(seconds=10))
    assert w.shift(timedelta(seconds=2)).earliest==t+timedelta(seconds=2)

def test_intersection():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);w=ExecutionWindow(t,t+timedelta(seconds=10))
    assert w.intersection(w)==w

def test_as_dict():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);w=ExecutionWindow(t,t+timedelta(seconds=10))
    assert w.as_dict()['earliest']==t.isoformat()

def test_from_dict():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);w=ExecutionWindow(t,t+timedelta(seconds=10))
    assert ExecutionWindow.from_dict(w.as_dict())==w

def test_plan():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);w=ExecutionWindow(t,t+timedelta(seconds=10))
    assert w.plan(t)=={'state':'ready','wait_seconds':0,'remaining_seconds':10}
