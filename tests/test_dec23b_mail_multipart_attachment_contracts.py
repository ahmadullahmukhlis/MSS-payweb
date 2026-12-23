from pyweb.mail_multipart_composer import *
from email.parser import BytesParser
from email.policy import default
def message(): return compose_message("a@example.com","b@example.com","Hi","Body")

def test_mail_address():
    assert mail_address("a@example.com")=="a@example.com"

def test_mail_recipient_list():
    assert mail_recipient_list(["a@example.com","b@example.com"])==("a@example.com","b@example.com")

def test_compose_recipients():
    assert compose_recipients("a@example.com",["b@example.com"],"Hi","x",reply_to="c@example.com")["Reply-To"]=="c@example.com"

def test_mail_attachment_name():
    assert mail_attachment_name("report.pdf")=="report.pdf"

def test_mail_add_attachment():
    assert mail_add_attachment(message(),b"x","a.txt").is_multipart()

def test_mail_attachment_inventory():
    assert mail_attachment_inventory(mail_add_attachment(message(),b"x","a.txt"))[0]["size"]==1

def test_mail_body_parts():
    assert mail_body_parts(message())["plain"].strip()=="Body"

def test_mail_message_bytes():
    assert b"Subject: Hi" in mail_message_bytes(message())

def test_mail_message_digest():
    assert len(mail_message_digest(message()))==64

def test_mail_attachment_total():
    assert mail_attachment_total(mail_add_attachment(message(),b"xyz","a.txt"))==3
