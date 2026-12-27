import pytest
from email.message import EmailMessage
from pyweb.mail_memory_transport import MemoryTransport


def mailbox():
    box = MemoryTransport()
    for subject in ("one", "two", "three"):
        message = EmailMessage()
        message["To"] = "test@example.com"
        message["Subject"] = subject
        message.set_content("body")
        box.send(message)
    return box


def test_window():
    box = mailbox()
    rows = box.window(1, 2)
    assert str(rows[0]["Subject"]) == "two"
    rows[0].replace_header("Subject", "changed")
    assert box.subjects() == ("one", "two", "three")
    with pytest.raises(ValueError):
        box.window(2, 1)


def test_window_subjects():
    box = mailbox()
    box.assert_window_subjects(1, 3, "two", "three")
    with pytest.raises(AssertionError):
        box.assert_window_subjects(1, 3, "one")


def test_window_recipients():
    box = mailbox()
    box.assert_window_recipients(1, 3, {"test@example.com":2})
    with pytest.raises(AssertionError):
        box.assert_window_recipients(1, 3, {})


def test_window_matching():
    box = mailbox()
    box.assert_window_matching(0, 2, lambda m: str(m["Subject"])=="two", 1)
    with pytest.raises(TypeError):
        box.assert_window_matching(0, 2, lambda m: 1, 2)


def test_window_bytes():
    box = mailbox()
    assert box.window_bytes(0, 3) == box.total_bytes()
    assert box.window_bytes(1, 1) == 0
