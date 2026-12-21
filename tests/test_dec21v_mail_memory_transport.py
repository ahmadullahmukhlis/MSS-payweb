import pytest
from email.message import EmailMessage
from pyweb.mail_memory_transport import MemoryTransport

def msg(subject="Hello"):
    m=EmailMessage()
    m["Subject"]=subject
    m["From"]="sender@example.com"
    m["To"]="recipient@example.com"
    m["Message-ID"]="<1@example.com>"
    m.set_content("hello")
    m.add_alternative("<b>hello</b>",subtype="html")
    return m

def transport():
    t=MemoryTransport(2);t.send(msg());return t

def test_batch():
    t=transport()
    with pytest.raises(OverflowError):
        t.send_many([msg(),msg()])
    assert len(t)==1 and t.send_many([msg()])==1

def test_at():
    assert transport().message_at(0)["Subject"]=="Hello"

def test_ids():
    assert transport().message_ids()==("<1@example.com>",)

def test_matching():
    assert len(transport().matching_message_id("<1@example.com>"))==1

def test_unique():
    t=transport();t.assert_unique_message_ids();t.send(msg())
    with pytest.raises(AssertionError):
        t.assert_unique_message_ids()

def test_sender():
    transport().assert_sender("sender@example.com")

def test_no_subject():
    transport().assert_no_subject("Other")

def test_attachments():
    assert transport().attachment_inventory()==((),)

def test_pop():
    t=transport()
    assert t.pop_first()["Subject"]=="Hello" and t.pop_first() is None

def test_html():
    transport().assert_html_contains("Hello","<b>hello</b>")
