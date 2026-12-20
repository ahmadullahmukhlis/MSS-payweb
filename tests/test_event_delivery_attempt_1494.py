import pytest
from datetime import datetime,timedelta,timezone
from pyweb.event_delivery_attempt import DeliveryAttempt
def test_attempt():
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    d=timedelta(seconds=5)
    assert DeliveryAttempt(1,t,False).retry_at(d,maximum_attempts=2)==t+d
    assert DeliveryAttempt(2,t,False).retry_at(d,maximum_attempts=2) is None
    assert DeliveryAttempt(1,t,True).retry_at(d,maximum_attempts=2) is None
    with pytest.raises(ValueError): DeliveryAttempt(0,t,False)
    with pytest.raises(ValueError): DeliveryAttempt(1,t,False).retry_at(-d,maximum_attempts=2)
