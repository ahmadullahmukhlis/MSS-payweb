import pytest
from pyweb import mail_transport_failover as m
def test_failover():
    def unavailable(_):raise m.ConfirmedNotDelivered()
    result=m.send_failover({"first":unavailable,"second":lambda _:42},"message")
    assert m.require_submission(result)==42
    assert m.rejected_transports(result)==("first",)
    assert m.public_report(result)["submitted"]
def test_ambiguous_not_retried():
    calls=[]
    def ambiguous(_):raise TimeoutError()
    with pytest.raises(TimeoutError):
        m.send_failover({"a":ambiguous,"b":lambda _:calls.append(1)},"message")
    assert calls==[]
