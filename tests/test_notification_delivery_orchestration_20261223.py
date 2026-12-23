
import pytest
from pyweb.advanced import Notifications

def test_delivery():
    n=Notifications()
    def fail(r,m):
        raise RuntimeError("delivery failed")
    assert n.register_many({"sms":fail,"mail":lambda r,m:(r,m)})==2
    assert n.require_channels(["mail"])==("mail",)
    assert n.channels_under("ma")==("mail",)
    result=n.send_settled(["sms","mail"],"a","b")
    assert result["results"]=={"mail":("a","b")}
    assert isinstance(result["errors"]["sms"],RuntimeError)
    assert n.send_first_success(["sms","mail"],"a","b")==("mail",("a","b"))
    assert n.send_filtered(["sms","mail"],"a","b",predicate=lambda k,r:k=="mail")=={"mail":("a","b")}
    assert n.send_per_channel({"mail":"custom"},"a")=={"mail":("a","custom")}
    assert len(n.send_batch_settled(["mail"],["a","b"],"x"))==2
    with n.temporary_channel("mail",lambda r,m:"temp"):
        assert n.send_to("mail","a","b")=="temp"
    assert n.send_to("mail","a","b")==("a","b")
    assert n.clear_channels()==2
    assert n.channel_count()==0

def test_preflight():
    n=Notifications()
    with pytest.raises(ValueError):
        n.register_many({"mail":lambda r,m:None,"bad":0})
    assert n.channel_count()==0
