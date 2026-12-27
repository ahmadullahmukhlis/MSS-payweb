from unittest.mock import patch
import pytest
from pyweb.services import Mailer
from pyweb.watcher_hooks import Buffer, CURRENT

def test_plain_mail_and_html_share_observed_transport():
    mailer = Mailer("localhost", starttls=False)
    buffer = Buffer(None, "test", 10, 100)
    token = CURRENT.set(buffer)
    try:
        with patch("pyweb.services.smtplib.SMTP") as smtp:
            transport = smtp.return_value.__enter__.return_value
            mailer.send("from@example.test", "to@example.test", "subject", "text")
            mailer.send_html("from@example.test", "to@example.test", "subject", text="text", html="<p>text</p>")
            assert transport.send_message.call_count == 2
            for call in transport.send_message.call_args_list:
                assert call.kwargs["to_addrs"] == ["to@example.test"]
    finally:
        CURRENT.reset(token)
    assert [(e["kind"], e["action"], e["outcome"]) for e in buffer.events] == [("mail", "send", "ok")] * 2

def test_missing_recipient_rejected_before_transport():
    with patch("pyweb.services.smtplib.SMTP") as smtp:
        with pytest.raises(ValueError):
            Mailer("localhost").send("from@example.test", "", "subject", "text")
        smtp.assert_not_called()

def test_transport_errors_are_observed():
    buffer = Buffer(None, "test", 10, 100)
    token = CURRENT.set(buffer)
    try:
        with patch("pyweb.services.smtplib.SMTP", side_effect=OSError("offline")):
            with pytest.raises(OSError):
                Mailer("localhost").send("from@example.test", "to@example.test", "subject", "text")
    finally:
        CURRENT.reset(token)
    assert buffer.events[0]["outcome"] == "error"
