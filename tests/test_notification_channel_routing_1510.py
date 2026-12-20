import pytest
from pyweb.notification_channel_routing import resolve_channels
def test_routing():
    channels={"mail":lambda:None,"sms":lambda:None}
    assert resolve_channels([],channels)==()
    assert resolve_channels(["mail","sms"],channels)==("mail","sms")
    assert resolve_channels(["mail","mail"],channels)==("mail",)
    assert resolve_channels(["mail","sms"],channels,disabled=["sms"])==("mail",)
    with pytest.raises(ValueError): resolve_channels(["unknown"],channels)
