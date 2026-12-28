from itertools import repeat
import pytest
from pyweb import mail_address_envelope as m

def test_constructor_caps_raw_recipient_inventory():
    with pytest.raises(ValueError):m.MailEnvelope("a@example.org",repeat("b@example.org"))
    with pytest.raises(ValueError):m.MailEnvelope("a@example.org",["b@example.org"]*101)

def test_recipient_mapping_rejected_at_both_entry_points():
    envelope=m.MailEnvelope("a@example.org",["b@example.org"])
    for values in ({"b@example.org":True},b"invalid",None):
        with pytest.raises(ValueError):m.MailEnvelope("a@example.org",values)
        with pytest.raises(ValueError):envelope.with_recipients(values)

def test_mailbox_byte_budget():
    with pytest.raises(ValueError):m.mailbox("a@"+"é"*130+".org")

def test_idna_expansion_budget():
    domain=".".join(["é"*40]*6)
    with pytest.raises(ValueError):m.domain_policy([domain])
    with pytest.raises(ValueError):m.canonical_idna_mailbox("a@"+domain)

def test_domain_mapping_rejected():
    for check in (m.domain_policy,m.mail_domain_inventory):
        with pytest.raises(ValueError):check({"example.org":True})

def test_idna_envelope_type_checked():
    with pytest.raises(TypeError):m.envelope_idna_canonical(object())

def test_existing_normalization_unchanged():
    envelope=m.MailEnvelope("a@EXAMPLE.org",["b@EXAMPLE.org","b@example.org"])
    assert m.envelope_idna_canonical(envelope).recipients==("b@example.org",)
    assert m.domain_policy(["EXAMPLE.org"])==frozenset({"example.org"})
