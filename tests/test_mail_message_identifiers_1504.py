import pytest
from email.message import EmailMessage
from pyweb.mail_message_identifiers import message_id,apply_message_id
def test_identifiers():
    assert message_id("EXAMPLE.org").endswith("@example.org>")
    assert message_id("example.org")!=message_id("example.org")
    m=EmailMessage()
    assert apply_message_id(m,"example.org")==str(m["Message-ID"])
    with pytest.raises(ValueError): apply_message_id(m,"example.org")
    with pytest.raises(ValueError): message_id("bad\nexample.org")
