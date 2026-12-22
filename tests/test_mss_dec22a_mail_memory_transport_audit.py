from pyweb import mail_memory_transport as m
from email.message import EmailMessage
import pytest
def message(subject='Hi'):
    e=EmailMessage();e['Subject']=subject;e['To']='a@example.com';e['From']='b@example.com';e.set_content('Hello');return e
def transport():
    t=m.MemoryTransport(3);t.send(message());return t

def test_mailbox_raw_snapshot():
    assert len(transport().mailbox_raw_snapshot())==1

def test_mailbox_digest_inventory():
    assert len(transport().mailbox_digest_inventory()[0])==64

def test_mailbox_byte_sizes():
    assert transport().mailbox_byte_sizes()[0]>0

def test_mailbox_require_budget():
    assert transport().mailbox_require_budget(10000)>0

def test_mailbox_recipient_counts():
    assert transport().mailbox_recipient_counts()=={'a@example.com':1}

def test_mailbox_require_recipients():
    assert transport().mailbox_require_recipients({'a@example.com':1})=={'a@example.com':1}

def test_mailbox_subject_counts():
    assert transport().mailbox_subject_counts()=={'Hi':1}

def test_mailbox_assert_no_bcc():
    assert transport().mailbox_assert_no_bcc()

def test_mailbox_assert_content_type():
    assert transport().mailbox_assert_content_type('Hi','text/plain')

def test_mailbox_assert_digest_sequence():
    assert _digest()

def _digest():
    t=transport();return t.mailbox_assert_digest_sequence(t.mailbox_digest_inventory())==t.mailbox_digest_inventory()
def test_bcc_exposure():
    t=m.MemoryTransport();e=message();e['Bcc']='hidden@example.com';t.send(e)
    with pytest.raises(AssertionError): t.mailbox_assert_no_bcc()
