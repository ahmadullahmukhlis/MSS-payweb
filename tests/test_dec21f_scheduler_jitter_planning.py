from pyweb.scheduler_bounded_jitter import jitter_offset,jitter_batch,jitter_series,jitter_window,jitter_report,jitter_before_many,jitter_sorted,jitter_collisions,jitter_spread,require_jitter_budget

def test_jitter_offset():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert 0<=jitter_offset('a',t,5)<=5

def test_jitter_batch():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert set(jitter_batch(['a','b'],t,0).values())=={t}

def test_jitter_series():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert jitter_series('a',[t],0)==(t,)

def test_jitter_window():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert jitter_window('a',t,t+timedelta(seconds=2),t+timedelta(seconds=3),0)==t+timedelta(seconds=2)

def test_jitter_report():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert jitter_report('a',t,0)['offset_seconds']==0

def test_jitter_before_many():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert jitter_before_many(['a'],t,t,10)=={'a':t}

def test_jitter_sorted():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert jitter_sorted(['b','a'],t,0)==(('a',t),('b',t))

def test_jitter_collisions():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert jitter_collisions(['a','b'],t,0)=={t:('a','b')}

def test_jitter_spread():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert jitter_spread(['a','b'],t,0)==0

def test_require_jitter_budget():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert require_jitter_budget('a',t,t,0)==t
