from itertools import repeat
import pytest
from pyweb.event_subscription_patterns import matching_subscriptions

def test_matching_inventory():
    assert matching_subscriptions(["orders.*","users.*","orders.created","orders.*"],"orders.created")==("orders.*","orders.created")
    with pytest.raises(ValueError):
        matching_subscriptions(repeat("orders.*"),"orders.created")
    with pytest.raises(ValueError):
        matching_subscriptions([],"orders..created")
