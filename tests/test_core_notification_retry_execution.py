import pytest
from pyweb.notification_delivery_summary import ChannelResult, execute_delivery_retry


def test_retry_only_failed_and_deferred():
    rows = [ChannelResult("mail","accepted"), ChannelResult("sms","failed"), ChannelResult("push","deferred")]
    report = execute_delivery_retry(rows, lambda c:ChannelResult(c,"accepted"))
    assert report["attempted"] == ("sms","push")
    assert report["summary"]["accepted"] == 3


def test_budget_preflight():
    rows = [ChannelResult("sms","failed")]
    with pytest.raises(ValueError, match="budget"):
        execute_delivery_retry(rows, lambda c:pytest.fail("called"), maximum=0)


def test_deferred_policy():
    rows = [ChannelResult("push","deferred")]
    report = execute_delivery_retry(rows, lambda c:pytest.fail("called"), allow_deferred=False)
    assert report["attempted"] == ()
    assert report["summary"]["deferred"] == 1


def test_outcome_identity():
    with pytest.raises(ValueError, match="outcome"):
        execute_delivery_retry([ChannelResult("sms","failed")], lambda c:ChannelResult("mail","accepted"))


def test_error_policy():
    def send(channel):
        raise RuntimeError("private provider details")
    rows = [ChannelResult("sms","failed")]
    with pytest.raises(RuntimeError):
        execute_delivery_retry(rows, send)
    report = execute_delivery_retry(rows, send, continue_on_error=True)
    assert report["errors"] == {"sms":"RuntimeError"}
    assert report["summary"]["failed"] == 1
