from pyweb.notification_read_state import ReadState

def test_is_read():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);r=ReadState(t)
    assert not r.is_read()

def test_age_seconds():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);r=ReadState(t)
    assert r.age_seconds(t+timedelta(seconds=10))==10

def test_unread_seconds():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);r=ReadState(t)
    assert r.unread_seconds(t+timedelta(seconds=5))==5

def test_read_before():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);r=ReadState(t)
    assert r.mark_read(t).read_before(t)

def test_overdue():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);r=ReadState(t)
    assert r.overdue(t+timedelta(seconds=5),timedelta(seconds=5))

def test_as_dict():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);r=ReadState(t)
    assert r.as_dict()['read_at'] is None

def test_from_dict():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);r=ReadState(t)
    assert ReadState.from_dict(r.as_dict())==r

def test_merge():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);r=ReadState(t)
    assert r.merge(r.mark_read(t)).is_read()

def test_read_state():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);r=ReadState(t)
    assert r.read_state(t)=='unread'

def test_summary():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);r=ReadState(t)
    assert r.summary(t)['state']=='unread'
