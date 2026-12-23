import pytest
from pyweb.services import Mailer

@pytest.fixture
def mailer():
    return Mailer("localhost", starttls=False)


def test_compose_text(mailer):
    assert mailer.compose_text("a@example.test", "b@example.test", "Subject", "Hi").get_body().get_content().strip() == "Hi"

def test_compose_html(mailer):
    assert mailer.compose_html("a@example.test", "b@example.test", "Subject", text="Hi", html="<p>Hi</p>").get_body(("html",)).get_content().strip() == "<p>Hi</p>"

def test_add_attachment(mailer):
    assert next(mailer.add_attachment(mailer.compose_text("a@example.test", "b@example.test", "S", "x"), b"abc", "a.bin").iter_attachments()).get_payload(decode=True) == b"abc"

def test_with_reply_to(mailer):
    assert str(mailer.with_reply_to(mailer.compose_text("a@example.test", "b@example.test", "S", "x"), "c@example.test")["Reply-To"]) == "c@example.test"

def test_with_cc(mailer):
    assert str(mailer.with_cc(mailer.compose_text("a@example.test", "b@example.test", "S", "x"), ["c@example.test"])["Cc"]) == "c@example.test"

def test_with_bcc(mailer):
    assert str(mailer.with_bcc(mailer.compose_text("a@example.test", "b@example.test", "S", "x"), ["c@example.test"])["Bcc"]) == "c@example.test"

def test_envelope_recipients(mailer):
    assert mailer.envelope_recipients(mailer.with_bcc(mailer.compose_text("a@example.test", "b@example.test", "S", "x"), ["c@example.test"])) == ("b@example.test", "c@example.test")

def test_serialize_message(mailer):
    assert b"Bcc:" not in mailer.serialize_message(mailer.with_bcc(mailer.compose_text("a@example.test", "b@example.test", "S", "x"), ["c@example.test"]))

def test_send_message(mailer):
    assert callable(mailer.send_message)

def test_send_html(mailer):
    assert callable(mailer.send_html)

def test_delivery_uses_envelope(mailer, monkeypatch):
    from unittest.mock import MagicMock
    smtp = MagicMock()
    monkeypatch.setattr("pyweb.services.smtplib.SMTP", smtp)
    connection = smtp.return_value.__enter__.return_value
    connection.send_message.return_value = {}
    msg = mailer.compose_text("a@example.test", "b@example.test", "S", "x")
    mailer.with_bcc(msg, ["c@example.test"])
    assert mailer.send_message(msg) == {}
    connection.send_message.assert_called_once_with(msg, to_addrs=["b@example.test", "c@example.test"])

def test_send_html(mailer, monkeypatch):
    from unittest.mock import MagicMock
    delivery = MagicMock(return_value={})
    monkeypatch.setattr(mailer, "send_message", delivery)
    assert mailer.send_html("a@example.test", "b@example.test", "S", text="Hi", html="<b>Hi</b>") == {}
    assert delivery.call_args.args[0].is_multipart()
