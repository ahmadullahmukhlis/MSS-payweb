import hashlib
import pytest
from pyweb.services import Mailer

def test_attachment_inventory():
    mail = Mailer("localhost")
    message = mail.compose_text("a@example.com","b@example.com","Test","Body")
    assert mail.attachment_inventory(message) == ()
    mail.add_attachment(message,b"abc","a.txt",media_type="text/plain")
    assert mail.attachment_inventory(message, maximum_bytes=3) == (
        {"filename":"a.txt","media_type":"text/plain","size":3,"sha256":hashlib.sha256(b"abc").hexdigest()},)
    with pytest.raises(ValueError):
        mail.attachment_inventory(message, maximum_bytes=2)
