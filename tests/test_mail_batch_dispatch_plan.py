import pytest
from pyweb.mail_batch_dispatch_plan import MailItem, prepare_mail_batch
def item(recipient='a@example.com',subject='Hi',body='Hello'): return MailItem(recipient,subject,body)
def run(items,**kw): return prepare_mail_batch('sender@example.com',items,**kw)

def test_one_mail():
    assert run([item()])[0].recipients()==['a@example.com']

def test_subject():
    assert str(run([item()])[0].message['Subject'])=='Hi'

def test_body():
    assert run([item()])[0].message.get_content().strip()=='Hello'

def test_independent_recipients():
    assert [m.recipients() for m in run([item(),item('b@example.com')])]==[['a@example.com'],['b@example.com']]

def test_duplicate_recipient():
    with pytest.raises(ValueError): run([item(),item()])

def test_header_injection():
    with pytest.raises(ValueError): run([item(subject='Hi\nBcc: x')])

def test_invalid_body():
    with pytest.raises(ValueError): run([item(body=None)])

def test_byte_budget():
    with pytest.raises(ValueError): run([item()],maximum_bytes=2)

def test_count_budget():
    with pytest.raises(ValueError): run([item(),item('b@example.com')],maximum=1)

def test_empty_batch():
    assert run([])==()
