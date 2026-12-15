import pytest
from unittest.mock import Mock
from pyweb.advanced import Notifications
def test_registration_validation_preserves_existing_channel():
    n=Notifications()
    sender=Mock(return_value="ok")
    n.register("email",sender)
    with pytest.raises(ValueError):n.register("email",None)
    with pytest.raises(ValueError):n.register("",sender)
    assert n.send(["email"],"user","message")=={"email":"ok"}
