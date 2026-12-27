import hashlib
import pytest
from email.message import EmailMessage
from pyweb.mail_inbound_mime import *
def message():
    m=EmailMessage();m["Subject"]="test";m.set_content("plain");m.add_alternative("<p>html</p>",subtype="html");m.add_attachment(b"x",maintype="application",subtype="octet-stream",filename="x.bin");return m
def test_html():
    assert "<p>html</p>" in html_body(message())
    with pytest.raises(ValueError):html_body(message(),maximum=1)
def test_header():
    assert unique_header(message(),"Subject")=="test"
def test_lookup():
    assert attachment_by_name(message(),"x.bin").data==b"x"
def test_require():
    with pytest.raises(LookupError):require_attachment(message(),"missing")
def test_digest():
    assert attachment_verify(message(),"x.bin",hashlib.sha256(b"x").hexdigest())
