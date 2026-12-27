import pytest
from email.message import EmailMessage
from pyweb.mail_multipart_composer import *
def rows():return [("a.bin",b"a","application/octet-stream")]
def test_plan():assert mail_attachment_plan(rows())==tuple(rows())
def test_add():
    m=EmailMessage();mail_add_attachments(m,rows());assert mail_attachment_total(m)==1
def test_manifest():
    m=EmailMessage();mail_add_attachments(m,rows());assert len(mail_attachment_manifest(m)[0]["sha256"])==64
def test_budget():
    m=EmailMessage();mail_add_attachments(m,rows())
    with pytest.raises(ValueError):mail_require_attachment_budget(m,0)
def test_has():
    m=EmailMessage();mail_add_attachments(m,rows());assert mail_has_attachment(m,"a.bin")
