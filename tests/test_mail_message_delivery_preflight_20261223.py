import pytest
from pyweb.mail_composition import Mail
@pytest.fixture
def m():
    return Mail("sender@example.com","Hello","text").to("to@example.com").cc("cc@example.com").bcc("hidden@example.com").attach("a.txt",b"abc")

def test_sender_address(m):
    assert m.sender_address()=="sender@example.com"

def test_reply_to_addresses(m):
    assert m.reply_to("reply@example.com").reply_to_addresses()==("reply@example.com",)

def test_clone(m):
    assert m.clone().clear_recipients().recipient_count()==0 and m.recipient_count()==3

def test_attachment_digests(m):
    assert m.attachment_digests()[0][1]=="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"

def test_serialized_size(m):
    assert m.serialized_size()==len(m.as_bytes())

def test_enforce_message_budget(m):
    assert m.enforce_message_budget(100000) is m

def test_recipient_domains(m):
    assert m.recipient_domains()==("example.com",)

def test_require_recipient_domains(m):
    assert m.require_recipient_domains(["example.com"]) is m

def test_delivery_preflight(m):
    assert m.delivery_preflight()["recipients"]==3

def test_clear_reply_to(m):
    assert m.reply_to("reply@example.com").clear_reply_to().reply_to_addresses()==()
