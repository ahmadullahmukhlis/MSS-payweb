from datetime import datetime,timedelta,timezone
from pyweb.event_delivery_attempt import DeliveryAttempt

def test_delivery_backoff():
    now=datetime(2026,1,1,tzinfo=timezone.utc)
    assert DeliveryAttempt(3,now,False).retry_with_backoff(base_seconds=5,cap_seconds=10)==now+timedelta(seconds=10)
    assert DeliveryAttempt(5,now,False).retry_with_backoff() is None
    assert DeliveryAttempt(1,now,True).retry_with_backoff() is None
