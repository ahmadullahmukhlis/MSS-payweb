from email.message import EmailMessage
import pytest
from pyweb.mail_attachment_budget import Attachment,attach_files

def test_cumulative_budget():
    msg=EmailMessage()
    msg.set_content("Hi")
    attach_files(msg,[Attachment("a.txt",b"123")],maximum=5)
    with pytest.raises(ValueError):
        attach_files(msg,[Attachment("b.txt",b"456")],maximum=5)
    assert len(list(msg.iter_attachments()))==1
