from email.message import EmailMessage
import pytest
from pyweb.mail_message_identifiers import ensure_message_id,read_message_id

def test_valid_existing_preserved():
    message=EmailMessage()
    message["Message-ID"]="<local@EXAMPLE.COM>"
    assert ensure_message_id(message,"example.org")=="<local@EXAMPLE.COM>"
    assert read_message_id(message)=="<local@example.com>"

@pytest.mark.parametrize("value",["<a..b@example.com>","<a@-example.com>","<a@example..com>"])
def test_invalid_existing(value):
    message=EmailMessage()
    message["Message-ID"]=value
    with pytest.raises(ValueError):ensure_message_id(message,"example.org")
