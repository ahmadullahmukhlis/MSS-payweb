from pyweb.mail_composition import Mail
import pytest

@pytest.fixture
def m():
    return Mail('sender@example.com','Subject').to('a@example.com','b@example.com').cc('c@example.com').bcc('secret@example.com')

def test_remove_to(m):
    assert m.remove_to('a@example.com').to_addresses()==('b@example.com',)

def test_remove_cc(m):
    assert m.remove_cc('c@example.com').cc_addresses()==()

def test_remove_bcc(m):
    assert m.remove_bcc('secret@example.com').bcc_addresses()==()

def test_clear_to(m):
    assert m.clear_to().to_addresses()==()

def test_clear_cc(m):
    assert m.clear_cc().cc_addresses()==()

def test_clear_bcc(m):
    assert m.clear_bcc().bcc_addresses()==()

def test_has_recipient(m):
    assert m.has_recipient('secret@example.com')

def test_recipient_count(m):
    assert m.recipient_count()==4

def test_enforce_recipient_budget(m):
    assert m.enforce_recipient_budget(4) is m

def test_public_recipient_count(m):
    assert m.public_recipient_count()==3

def test_bcc_remains_private(m):
    assert b'secret@example.com' not in m.as_bytes()
    with pytest.raises(ValueError): m.enforce_recipient_budget(3)
