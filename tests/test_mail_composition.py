import pytest
from pyweb.mail_composition import *
class FakeSMTP:
    def send_message(self,message,to_addrs):return to_addrs

def test_to():
    assert Mail('a@example.org','Hi').to('b@example.org').recipients()==['b@example.org']

def test_cc():
    assert Mail('a@example.org','Hi').cc('c@example.org').recipients()==['c@example.org']

def test_bcc():
    assert b'Bcc:' not in Mail('a@example.org','Hi').bcc('b@example.org').as_bytes()

def test_reply_to():
    assert str(Mail('a@example.org','Hi').reply_to('b@example.org').message['Reply-To'])=='b@example.org'

def test_html():
    assert Mail('a@example.org','Hi').html('<b>Hi</b>').message.is_multipart()

def test_attach():
    assert Mail('a@example.org','Hi').attach('a.txt',b'a').preview()['attachments']==1

def test_message_id():
    assert Mail('a@example.org','Hi').message_id().startswith('<')

def test_priority():
    assert str(Mail('a@example.org','Hi').priority(1).message['X-Priority'])=='1'

def test_recipients():
    assert len(Mail('a@example.org','Hi').to('b@example.org').cc('b@example.org').recipients())==1

def test_as_bytes():
    assert b'Subject: Hi' in Mail('a@example.org','Hi').as_bytes()

def test_send():
    assert Mail('a@example.org','Hi').to('b@example.org').send(FakeSMTP())==['b@example.org']

def test_preview():
    assert Mail('a@example.org','Hi').preview()['subject']=='Hi'
