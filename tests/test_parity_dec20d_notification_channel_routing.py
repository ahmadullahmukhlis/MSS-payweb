from itertools import repeat
import pytest
from pyweb.notification_channel_routing import resolve_channels
def test_channel_inventory():
    channels={"mail":lambda:None,"sms":lambda:None}
    assert resolve_channels(["mail","sms","mail"],channels,disabled=["sms"])==("mail",)
    with pytest.raises(ValueError):resolve_channels(repeat("mail"),channels)
