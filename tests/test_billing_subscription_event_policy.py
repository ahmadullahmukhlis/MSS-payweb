import pytest
from pyweb.billing_subscription_event_policy import SubscriptionEvent,apply_event

def test_order():
    first=SubscriptionEvent("s",1,"active")
    second=SubscriptionEvent("s",2,"cancelled")
    assert apply_event(first,second)==second
    assert apply_event(second,first)==second
    assert apply_event(second,second)==second
    with pytest.raises(ValueError):apply_event(second,SubscriptionEvent("s",2,"active"))
