import pytest
from pyweb.notification_delivery_summary import ChannelResult,delivery_summary
def test_summary():
    assert delivery_summary([])["total"]==0
    s=delivery_summary([ChannelResult("mail","accepted"),ChannelResult("sms","failed"),ChannelResult("push","deferred"),ChannelResult("db","skipped")])
    assert s["total"]==4
    assert s["accepted"]==1
    assert s["failed"]==1
    assert s["deferred"]==s["skipped"]==1
    with pytest.raises(ValueError): ChannelResult("mail","unknown")
