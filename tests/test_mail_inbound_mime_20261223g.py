from email.message import EmailMessage
import pytest
from pyweb import mail_inbound_mime as m
def test_mail():
    message=EmailMessage()
    message["Subject"]="hello"
    message["From"]="Test <test@example.com>"
    message.set_content("Body")
    message.add_attachment(b"abc",maintype="application",subtype="octet-stream",filename="file.bin")
    parsed=m.mime_message(message.as_bytes())
    assert m.text_body(parsed).strip()=="Body"
    assert m.attachments(parsed)[0].data==b"abc"
    assert m.message_summary(parsed)["from"]==(("Test","test@example.com"),)
    assert m.attachment_manifest(parsed)[0]["bytes"]==3
def test_path():
    with pytest.raises(ValueError):m.attachment_name("../x")
