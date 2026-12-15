from unittest.mock import Mock
import pytest
from pyweb.advanced import Notifications
def test_unregister():
    notifications=Notifications()
    handler=Mock()
    notifications.register("mail",handler)
    assert notifications.unregister("mail") is True
    assert notifications.unregister("mail") is False
    with pytest.raises(ValueError):notifications.send(["mail"],"person","message")
    handler.assert_not_called()
