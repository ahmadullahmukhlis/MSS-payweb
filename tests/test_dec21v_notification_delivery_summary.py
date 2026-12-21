import pytest
from pyweb import notification_delivery_summary as n
A=n.ChannelResult("mail","failed");B=n.ChannelResult("sms","accepted");C=n.ChannelResult("mail","accepted")
def test_index():
    assert n.delivery_index([A,B])=={"mail":A,"sms":B}
    with pytest.raises(ValueError): n.delivery_index([A,C])
def test_pending(): assert n.delivery_pending([A],["mail","sms"])==("sms",)
def test_merge():
    assert n.delivery_merge_retry([A,B],[C])==(C,B)
    with pytest.raises(ValueError): n.delivery_merge_retry([B],[B])
def test_inventory(): assert n.delivery_require_inventory([A,B],["sms","mail"])==(B,A)
def test_required(): assert n.delivery_required_report([A,B],["mail","sms"])["unaccepted"]==("mail",)
def test_failed(): assert n.delivery_failed_channels([A,B])==("mail",)
def test_deferred(): assert n.delivery_deferred_channels([n.ChannelResult("mail","deferred")])==("mail",)
def test_plan(): assert n.delivery_retry_plan([A,B])==("mail",)
def test_report(): assert n.delivery_retry_report([A,B],[C])["retryable"]==()
def test_ratio():
    assert n.delivery_require_success_ratio([A,B],.5)==.5
    with pytest.raises(RuntimeError): n.delivery_require_success_ratio([A],.5)
