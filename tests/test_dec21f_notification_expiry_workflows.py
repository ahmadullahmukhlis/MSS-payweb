from pyweb.notification_expiration_policy import NotificationExpiry

def test_active():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);e=NotificationExpiry(t,timedelta(seconds=10))
    assert e.active(t) and not e.active(t-timedelta(seconds=1))

def test_age():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);e=NotificationExpiry(t,timedelta(seconds=10))
    assert e.age(t+timedelta(seconds=3))==timedelta(seconds=3)

def test_can_deliver():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);e=NotificationExpiry(t,timedelta(seconds=10))
    assert e.can_deliver(t,timedelta(seconds=9))

def test_renew():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);e=NotificationExpiry(t,timedelta(seconds=10))
    assert e.renew(t+timedelta(seconds=2)).expires_at==t+timedelta(seconds=12)

def test_with_ttl():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);e=NotificationExpiry(t,timedelta(seconds=10))
    assert e.with_ttl(timedelta(seconds=2)).expires_at==t+timedelta(seconds=2)

def test_extend():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);e=NotificationExpiry(t,timedelta(seconds=10))
    assert e.extend(timedelta(seconds=2)).ttl==timedelta(seconds=12)

def test_limit():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);e=NotificationExpiry(t,timedelta(seconds=10))
    assert e.limit(t+timedelta(seconds=5)).ttl==timedelta(seconds=5)

def test_as_dict():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);e=NotificationExpiry(t,timedelta(seconds=10))
    assert e.as_dict()['created_at']==t.isoformat()

def test_from_dict():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);e=NotificationExpiry(t,timedelta(seconds=10))
    assert NotificationExpiry.from_dict(e.as_dict())==e

def test_delivery_state():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);e=NotificationExpiry(t,timedelta(seconds=10))
    assert e.delivery_state(t)=='active'
