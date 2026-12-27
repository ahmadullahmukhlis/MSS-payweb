import pytest
from pyweb.paddle_subscriptions import subscription_status_summary

def test_invalid_service():
    with pytest.raises(TypeError):subscription_status_summary(None,'bad')
