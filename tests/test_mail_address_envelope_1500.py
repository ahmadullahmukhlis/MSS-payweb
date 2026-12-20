import pytest
from pyweb.mail_address_envelope import MailEnvelope,mailbox
def test_envelope():
    assert mailbox("a@example.org")=="a@example.org"
    assert MailEnvelope("a@example.org",["b@example.org"]*2).recipients==("b@example.org",)
    with pytest.raises(ValueError): mailbox("a@example.org\nBcc:x@example.org")
    with pytest.raises(ValueError): MailEnvelope("a@example.org",[])
    with pytest.raises(ValueError): MailEnvelope("a@example.org","b@example.org")
