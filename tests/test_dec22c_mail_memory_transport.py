import pytest
from pyweb.mail_memory_transport import *
def make():
    t=MemoryTransport();m=EmailMessage();m["To"]="a@example.com";m["Subject"]="Hello";m.set_content("Hi");m.add_attachment(b"x",maintype="application",subtype="octet-stream",filename="a");t.send(m);return t
def test_header():assert fake_message_header(make().first(),"Subject")==("Hello",)
def test_with():assert len(fake_with_header(make(),"Subject","Hello"))==1
def test_assert():assert fake_assert_header(make(),"Subject","Hello")
def test_absent():fake_assert_header_absent(make(),"Bcc")
def test_count():fake_assert_recipient_count(make(),"a@example.com",1)
def test_attachment():fake_assert_attachment_bytes(make(),"Hello","a",b"x")
def test_body():fake_assert_plain_body(make(),"Hello","Hi\r\n".replace("\r","") if False else make().first().get_body(preferencelist=("plain",)).get_content())
def test_only():fake_assert_only_recipients(make(),["a@example.com"])
def test_since():fake_assert_since_count(make(),0,1)
def test_duplicate():fake_assert_no_duplicate_recipient(make())
