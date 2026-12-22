from pyweb import mail_address_envelope as m
import pytest
def env(): return m.MailEnvelope('s@example.com',('a@example.com','b@other.com'))

def test_canonical_mailbox():
    assert m.canonical_mailbox('A@EXAMPLE.COM')=='A@example.com'

def test_mailbox_domain():
    assert m.mailbox_domain('A@EXAMPLE.COM')=='example.com'

def test_mail_domain_inventory():
    assert m.mail_domain_inventory(['EXAMPLE.COM'])==('example.com',)

def test_envelope_recipient_groups():
    assert m.envelope_recipient_groups(env())['example.com']==('a@example.com',)

def test_envelope_require_domains():
    assert m.envelope_require_domains(env(),['example.com','other.com'])==env()

def test_envelope_require_sender_domain():
    assert m.envelope_require_sender_domain(env(),['example.com'])==env()

def test_envelope_domain_report():
    assert m.envelope_domain_report(env(),['example.com'])['denied']==('other.com',)

def test_envelope_canonical():
    assert m.envelope_canonical(env())==env()

def test_envelope_require_unique():
    assert m.envelope_require_unique(env())==env()

def test_envelope_authorized():
    assert m.envelope_authorized(env(),actor=1,authorize=lambda *v:True,domains=['example.com','other.com'])==env()

def test_domain_denied():
    with pytest.raises(PermissionError): m.envelope_require_domains(env(),['example.com'])
