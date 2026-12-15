from unittest.mock import Mock
import pytest
from pyweb.advanced import Notifications

def test_invalid_channel_names_cannot_register():
    channels=Notifications()
    for name in (" ", "mail\n", "mail\x00"):
        with pytest.raises(ValueError):channels.register(name,Mock())
    assert not channels.channels
    channels.register("mail",Mock())
    assert "mail" in channels.channels
