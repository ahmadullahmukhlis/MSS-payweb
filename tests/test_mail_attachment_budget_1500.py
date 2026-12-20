import pytest
from email.message import EmailMessage
from pyweb.mail_attachment_budget import Attachment,attach_files
def test_attachments():
    m=EmailMessage()
    m.set_content("body")
    assert attach_files(m,[Attachment("a.txt",b"x","text/plain")]) is m
    a=list(m.iter_attachments())[0]
    assert a.get_filename()=="a.txt"
    assert a.get_payload(decode=True)==b"x"
    with pytest.raises(ValueError): attach_files(m,[Attachment("b",b"xx")],maximum=1)
    with pytest.raises(ValueError): Attachment("../x",b"x")
