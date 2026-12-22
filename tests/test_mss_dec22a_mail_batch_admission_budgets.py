from pyweb import mail_batch_dispatch_plan as m
import pytest
items=[m.MailItem('a@example.com','Hi','Hello'),m.MailItem('b@example.com','Hi','World')]
sender='sender@example.com'

def test_mail_batch_byte_budget():
    assert len(m.mail_batch_byte_budget(items))==2

def test_mail_batch_chunk_budget():
    assert len(m.mail_batch_chunk_budget(items,chunk_size=1))==2

def test_mail_batch_recipient_inventory():
    assert m.mail_batch_recipient_inventory(items)==('a@example.com','b@example.com')

def test_mail_batch_require_recipients():
    assert m.mail_batch_require_recipients(items,['a@example.com','b@example.com'])==tuple(items)

def test_mail_batch_subject_counts():
    assert m.mail_batch_subject_counts(items)=={'Hi':2}

def test_mail_batch_admission_report():
    assert m.mail_batch_admission_report(sender,items)['count']==2

def test_mail_batch_prepare_chunks():
    assert len(m.mail_batch_prepare_chunks(sender,items,chunk_size=1))==2

def test_mail_batch_dispatch_isolated():
    assert m.mail_batch_dispatch_isolated(sender,items,lambda v:1,actor=1,authorize=lambda *v:True)[0]['ok']

def test_mail_batch_dispatch_report():
    assert m.mail_batch_dispatch_report([{'index':0,'ok':False}])['failed']==(0,)

def test_mail_batch_require_dispatch():
    assert m.mail_batch_require_dispatch([{'index':0,'ok':True}])['succeeded']==1

def test_over_budget():
    with pytest.raises(ValueError): m.mail_batch_byte_budget(items,maximum_bytes=1)
