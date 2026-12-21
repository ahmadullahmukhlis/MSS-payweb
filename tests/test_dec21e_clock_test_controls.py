from pyweb.time_travel import Clock

def test_epoch_milliseconds():
    from datetime import datetime,timedelta,timezone
    instant=datetime(2026,1,1,tzinfo=timezone.utc);c=Clock(lambda:instant)
    assert c.epoch_milliseconds()==1767225600000

def test_iso_now():
    from datetime import datetime,timedelta,timezone
    instant=datetime(2026,1,1,tzinfo=timezone.utc);c=Clock(lambda:instant)
    assert c.iso_now()=='2026-01-01T00:00:00+00:00'

def test_seconds_since():
    from datetime import datetime,timedelta,timezone
    instant=datetime(2026,1,1,tzinfo=timezone.utc);c=Clock(lambda:instant)
    assert c.seconds_since(instant-timedelta(seconds=5))==5

def test_seconds_until():
    from datetime import datetime,timedelta,timezone
    instant=datetime(2026,1,1,tzinfo=timezone.utc);c=Clock(lambda:instant)
    assert c.seconds_until(instant+timedelta(seconds=5))==5

def test_has_passed():
    from datetime import datetime,timedelta,timezone
    instant=datetime(2026,1,1,tzinfo=timezone.utc);c=Clock(lambda:instant)
    assert c.has_passed(instant)

def test_deadline():
    from datetime import datetime,timedelta,timezone
    instant=datetime(2026,1,1,tzinfo=timezone.utc);c=Clock(lambda:instant)
    assert c.deadline(timedelta(days=1)).day==2

def test_advance_seconds():
    from datetime import datetime,timedelta,timezone
    instant=datetime(2026,1,1,tzinfo=timezone.utc);c=Clock(lambda:instant)
    assert (c.freeze(instant) is not None) and c.advance_seconds(5).second==5

def test_fork():
    from datetime import datetime,timedelta,timezone
    instant=datetime(2026,1,1,tzinfo=timezone.utc);c=Clock(lambda:instant)
    assert c.fork().now()==instant

def test_travel_seconds():
    from datetime import datetime,timedelta,timezone
    instant=datetime(2026,1,1,tzinfo=timezone.utc);c=Clock(lambda:instant)
    assert c.travel_seconds(5).__class__.__name__=='_GeneratorContextManager'

def test_snapshot():
    from datetime import datetime,timedelta,timezone
    instant=datetime(2026,1,1,tzinfo=timezone.utc);c=Clock(lambda:instant)
    assert c.snapshot()['frozen'] is False
