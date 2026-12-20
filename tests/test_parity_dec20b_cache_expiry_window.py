from datetime import datetime,timedelta,timezone
from pyweb.cache_expiry_window import ExpiryWindow

def test_expiry_boundaries():
    now=datetime(2026,1,1,tzinfo=timezone.utc)
    window=ExpiryWindow(now,timedelta(seconds=5),timedelta(seconds=10))
    assert window.expires_at==now+timedelta(seconds=15)
    assert window.fresh_remaining(now+timedelta(seconds=2))==timedelta(seconds=3)
    assert window.fresh_remaining(window.expires_at)==timedelta(0)
