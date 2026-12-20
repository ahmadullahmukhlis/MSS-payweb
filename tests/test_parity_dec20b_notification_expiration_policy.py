from datetime import datetime,timedelta,timezone
import pytest
from pyweb.notification_expiration_policy import NotificationExpiry

def test_absolute_expiry():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    end=start+timedelta(hours=1)
    assert NotificationExpiry.until(start,end).expires_at==end
    with pytest.raises(ValueError):
        NotificationExpiry.until(start,start)
