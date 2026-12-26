import hashlib
from email.message import EmailMessage

import pytest

from pyweb.mail_file_transport import FileTransport


@pytest.fixture
def mailbox(tmp_path):
    tmp_path.chmod(0o700)
    return FileTransport(tmp_path)


def send(mailbox, subject="hello", attachment=False):
    message = EmailMessage()
    message["From"] = "Sender <sender@example.com>"
    message["To"] = "Receiver <receiver@example.com>"
    message["Cc"] = "cc@example.com"
    message["Bcc"] = "secret@example.com"
    message["Message-ID"] = "<example@example.com>"
    message["Subject"] = subject
    message.set_content("test")
    if attachment:
        message.add_attachment(b"payload", maintype="application", subtype="octet-stream", filename="file.bin")
    return mailbox.send(message)


def test_messages_and_budget(mailbox):
    identity = send(mailbox)
    rows = mailbox.messages()
    assert rows[0][0] == identity
    assert rows[0][1]["Bcc"] is None
    with pytest.raises(ValueError):
        mailbox.messages(maximum_bytes=1)


def test_pagination(mailbox):
    ids = sorted(send(mailbox) for _ in range(3))
    first = mailbox.page(limit=2)
    assert [row["id"] for row in first["items"]] == ids[:2]
    second = mailbox.page(after=first["next"], limit=2)
    assert [row["id"] for row in second["items"]] == ids[2:]
    assert second["next"] is None


def test_subjects(mailbox):
    send(mailbox, "hello")
    send(mailbox, "world")
    assert sorted(mailbox.subjects()) == ["hello", "world"]


def test_matching_subject(mailbox):
    identity = send(mailbox)
    assert mailbox.matching_subject("hello") == (identity,)
    assert mailbox.matching_subject("other") == ()


def test_matching_recipient(mailbox):
    identity = send(mailbox)
    assert mailbox.matching_recipient("RECEIVER@example.com") == (identity,)
    assert mailbox.matching_recipient("cc@example.com") == (identity,)
    assert mailbox.matching_recipient("secret@example.com") == ()


def test_matching_sender(mailbox):
    identity = send(mailbox)
    assert mailbox.matching_sender("sender@example.com") == (identity,)


def test_matching_message_id(mailbox):
    identity = send(mailbox)
    assert mailbox.matching_message_id("<example@example.com>") == (identity,)


def test_attachment_inventory(mailbox):
    identity = send(mailbox, attachment=True)
    assert mailbox.attachment_inventory() == ({
        "id": identity, "filename": "file.bin", "content_type": "application/octet-stream",
        "bytes": 7, "sha256": hashlib.sha256(b"payload").hexdigest(),
    },)


def test_verify_digest(mailbox):
    identity = send(mailbox)
    assert mailbox.verify_digest(identity, hashlib.sha256(mailbox.read(identity)).hexdigest())
    assert not mailbox.verify_digest(identity, "0" * 64)
    with pytest.raises(ValueError):
        mailbox.verify_digest(identity, "invalid")


def test_assert_sent_to(mailbox):
    send(mailbox)
    mailbox.assert_sent_to("receiver@example.com")
    with pytest.raises(AssertionError):
        mailbox.assert_sent_to("unknown@example.com")
