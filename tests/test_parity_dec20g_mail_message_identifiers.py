from email.message import EmailMessage
from pyweb.mail_message_identifiers import ensure_message_id

def test_ensure_id():
    message=EmailMessage()
    value=ensure_message_id(message,"example.org")
    assert ensure_message_id(message,"example.org")==value
    assert len(message.get_all("Message-ID"))==1
