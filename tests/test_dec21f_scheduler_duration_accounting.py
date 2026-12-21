from pyweb.scheduler_duration_budget import DurationBudget

def test_consume():
    from datetime import datetime,timedelta,timezone
    b=DurationBudget(timedelta(seconds=10));t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert b.consume(timedelta(seconds=3)).maximum==timedelta(seconds=7)

def test_require():
    from datetime import datetime,timedelta,timezone
    b=DurationBudget(timedelta(seconds=10));t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert b.require(timedelta(seconds=2),timedelta(seconds=3))==timedelta(seconds=8)

def test_used_fraction():
    from datetime import datetime,timedelta,timezone
    b=DurationBudget(timedelta(seconds=10));t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert b.used_fraction(timedelta(seconds=5))==.5

def test_overrun():
    from datetime import datetime,timedelta,timezone
    b=DurationBudget(timedelta(seconds=10));t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert b.overrun(timedelta(seconds=11))==timedelta(seconds=1)

def test_fits_sequence():
    from datetime import datetime,timedelta,timezone
    b=DurationBudget(timedelta(seconds=10));t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert b.fits_sequence(timedelta(0),[timedelta(seconds=4),timedelta(seconds=5)])

def test_split():
    from datetime import datetime,timedelta,timezone
    b=DurationBudget(timedelta(seconds=10));t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert b.split([1,1])[0].maximum==timedelta(seconds=5)

def test_with_limit():
    from datetime import datetime,timedelta,timezone
    b=DurationBudget(timedelta(seconds=10));t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert b.with_limit(timedelta(seconds=5)).maximum==timedelta(seconds=5)

def test_require_at():
    from datetime import datetime,timedelta,timezone
    b=DurationBudget(timedelta(seconds=10));t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert b.require_at(t,t+timedelta(seconds=2),timedelta(seconds=3))==timedelta(seconds=8)

def test_as_dict():
    from datetime import datetime,timedelta,timezone
    b=DurationBudget(timedelta(seconds=10));t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert b.as_dict()=={'maximum_us':10000000}

def test_from_dict():
    from datetime import datetime,timedelta,timezone
    b=DurationBudget(timedelta(seconds=10));t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert DurationBudget.from_dict(b.as_dict())==b
