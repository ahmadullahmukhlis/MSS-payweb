from unittest.mock import Mock
import pytest
from pyweb.advanced import Notifications

def test_notification_preflight_prevents_partial_delivery():
    n=Notifications();email=Mock(return_value="sent");sms=Mock(return_value="queued")
    n.register("email",email);n.register("sms",sms)
    for names in (["email","unknown"],["email","email"],"email"):
        with pytest.raises(ValueError):n.send(names,"recipient","message")
    email.assert_not_called()
    assert n.send(["email","sms"],"recipient","message")=={"email":"sent","sms":"queued"}
    email.assert_called_once_with("recipient","message")
