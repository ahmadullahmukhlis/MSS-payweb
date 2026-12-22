import pytest
from pyweb.notification_delivery_summary import *
P=delivery_quorum_policy(["mail"],["sms"],1)
R=[ChannelResult("mail","accepted"),ChannelResult("sms","failed")]
S=[ChannelResult("mail","accepted"),ChannelResult("sms","accepted")]
def test_policy():assert P["minimum_optional"]==1
def test_report():assert not delivery_quorum_report(R,P)["ready"]
def test_require():assert delivery_quorum_require(S,P)["ready"]
def test_retry():assert delivery_quorum_retry(R,P)==("sms",)
def test_possible():assert delivery_quorum_possible(R,P)
def test_merge():assert delivery_quorum_merge(R,[S[1]],P)["quorum"]["ready"]
def test_digest():assert len(delivery_quorum_digest(P))==64
def test_compare():assert delivery_quorum_compare(R,S,P)["became_ready"]
def test_fleet():assert delivery_quorum_fleet({"a":S},{"a":P})["a"]["ready"]
def test_gate():
    with pytest.raises(RuntimeError):delivery_quorum_fleet_require({"a":R},{"a":P})
