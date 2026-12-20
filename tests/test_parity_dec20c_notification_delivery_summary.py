from itertools import repeat
import pytest
from pyweb.notification_delivery_summary import ChannelResult,channel_delivery_summary

def test_channel_summary():
    a=ChannelResult("mail","accepted")
    b=ChannelResult("mail","failed")
    c=ChannelResult("sms","deferred")
    result=channel_delivery_summary([a,b,c])
    assert result["mail"]["total"]==2
    assert result["sms"]["deferred"]==1
    with pytest.raises(ValueError):channel_delivery_summary(repeat(a))
