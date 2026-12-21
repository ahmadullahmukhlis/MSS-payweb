from pyweb.cache_expiry_window import ExpiryWindow

def test_stale_remaining():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);w=ExpiryWindow(t,timedelta(seconds=10),timedelta(seconds=5))
    assert w.stale_remaining(t+timedelta(seconds=12))==timedelta(seconds=3)

def test_remaining():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);w=ExpiryWindow(t,timedelta(seconds=10),timedelta(seconds=5))
    assert w.remaining(t)==timedelta(seconds=15)

def test_is_fresh():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);w=ExpiryWindow(t,timedelta(seconds=10),timedelta(seconds=5))
    assert w.is_fresh(t)

def test_is_stale():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);w=ExpiryWindow(t,timedelta(seconds=10),timedelta(seconds=5))
    assert w.is_stale(t+timedelta(seconds=10))

def test_expired():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);w=ExpiryWindow(t,timedelta(seconds=10),timedelta(seconds=5))
    assert w.expired(t+timedelta(seconds=15))

def test_renew():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);w=ExpiryWindow(t,timedelta(seconds=10),timedelta(seconds=5))
    assert w.renew(t+timedelta(seconds=20)).fresh_until==t+timedelta(seconds=30)

def test_with_lifetimes():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);w=ExpiryWindow(t,timedelta(seconds=10),timedelta(seconds=5))
    assert w.with_lifetimes(timedelta(seconds=2),timedelta(0)).expires_at==t+timedelta(seconds=2)

def test_as_dict():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);w=ExpiryWindow(t,timedelta(seconds=10),timedelta(seconds=5))
    assert w.as_dict()['fresh_us']==10000000

def test_from_dict():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);w=ExpiryWindow(t,timedelta(seconds=10),timedelta(seconds=5))
    assert ExpiryWindow.from_dict(w.as_dict())==w

def test_read_policy():
    from datetime import datetime,timedelta,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);w=ExpiryWindow(t,timedelta(seconds=10),timedelta(seconds=5))
    assert w.read_policy(t+timedelta(seconds=12),allow_stale=False)=={'state':'stale','serve':False,'refresh':True}
