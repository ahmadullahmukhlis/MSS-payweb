from pyweb import mail_attachment_budget as m
from email.message import EmailMessage
import pytest
a=m.Attachment('a.txt',b'a','text/plain')
b=m.Attachment('b.bin',b'bc')
def message():
    msg=EmailMessage();msg.set_content('hello');return m.attach_files(msg,[a,b])

def test_attachment_total_bytes():
    assert m.attachment_total_bytes([a,b])==3

def test_attachment_media_types():
    assert m.attachment_media_types([a,b])==('text/plain','application/octet-stream')

def test_attachment_select_media():
    assert m.attachment_select_media([a,b],['text/plain'])==(a,)

def test_attachment_require_media():
    assert m.attachment_require_media([a],['text/plain'])==(a,)

def test_attachment_require_each_size():
    assert m.attachment_require_each_size([a,b],2)==(a,b)

def test_attachment_remaining_bytes():
    assert m.attachment_remaining_bytes(message(),maximum=5)==2

def test_attachment_remaining_count():
    assert m.attachment_remaining_count(message(),count_limit=3)==1

def test_attachment_digest_map():
    assert m.attachment_digest_map([a])=={'a.txt':m.attachment_digest(a)}

def test_attachment_verify_manifest():
    assert m.attachment_verify_manifest([a],m.attachment_digest_map([a]))

def test_attach_with_policy():
    assert _attach()==('a.txt',)

def _attach():
    msg=EmailMessage();msg.set_content('hello')
    m.attach_with_policy(msg,[a],media_types=['text/plain'],each_maximum=1)
    return m.attachment_names(msg)

def test_policy_rejection():
    msg=EmailMessage();msg.set_content('hello')
    with pytest.raises(ValueError): m.attach_with_policy(msg,[a,b],media_types=['text/plain'],each_maximum=2)
    assert m.attachment_names(msg)==()
