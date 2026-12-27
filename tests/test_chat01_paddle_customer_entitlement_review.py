from unittest.mock import Mock
import pytest
from pyweb.paddle_subscriptions import PaddleSubscriptions,subscription_entitlement,require_subscription_entitlement
@pytest.mark.parametrize("state,allowed",[( "active",True),("trialing",True),("paused",False),("past_due",False),("canceled",False)])
def test_entitlement(state,allowed):
    service=PaddleSubscriptions(Mock(),b"test")
    service.get=Mock(return_value={"id":"sub_test","status":state,"event_us":100})
    assert subscription_entitlement(service,"ctm_test","sub_test")["allowed"] is allowed
    service.get.assert_called_once_with("ctm_test","sub_test")
def test_policy():
    service=PaddleSubscriptions(Mock(),b"test")
    service.get=Mock(return_value={"id":"sub_test","status":"trialing","event_us":100})
    assert subscription_entitlement(service,"ctm_test","sub_test",allow_trial=False)["reason"]=="trial_disabled"
    assert subscription_entitlement(service,"ctm_test","sub_test",observed_since=101)["reason"]=="stale"
    assert require_subscription_entitlement(service,"ctm_test","sub_test",observed_since=100)["status"]=="trialing"
    service.get.return_value=None
    with pytest.raises(PermissionError):require_subscription_entitlement(service,"ctm_test","sub_test")
    with pytest.raises(ValueError):subscription_entitlement(service,"ctm_test","sub_test",observed_since=True)
