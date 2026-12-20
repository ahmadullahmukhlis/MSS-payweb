import pytest
from datetime import datetime,timedelta,timezone
from pyweb.notification_expiration_policy import NotificationExpiry
def test_expiry():
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    d=timedelta(seconds=10)
    e=NotificationExpiry(t,d)
    assert e.expires_at==t+d
    assert not e.expired(t)
    assert e.expired(t+d)
    assert e.remaining(t+d*2)==timedelta(0)
    with pytest.raises(ValueError): NotificationExpiry(t,timedelta(0))
