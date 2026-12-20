import pytest
from pyweb.event_subscription_patterns import matches_subscription
def test_patterns():
    assert matches_subscription("order.created","order.created")
    assert matches_subscription("order.*","order.paid")
    assert not matches_subscription("order.*","order.item.paid")
    assert not matches_subscription("order.*","user.created")
    with pytest.raises(ValueError): matches_subscription("order.**","order.paid")
