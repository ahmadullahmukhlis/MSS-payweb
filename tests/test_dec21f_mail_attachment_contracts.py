from pyweb.mail_attachment_budget import Attachment,attach_files
from pyweb.mail_attachment_budget import attachment_size,attachment_digest,attachment_metadata,attachment_inventory,attachment_names,attachment_report,require_unique_attachments,attach_unique,attachment_by_name,verify_attachment

def test_attachment_size():
    from email.message import EmailMessage
    m=EmailMessage();m.set_content('hello');a=Attachment('a.txt',b'abc','text/plain')
    assert attachment_size(a)==3

def test_attachment_digest():
    from email.message import EmailMessage
    m=EmailMessage();m.set_content('hello');a=Attachment('a.txt',b'abc','text/plain')
    assert len(attachment_digest(a))==64

def test_attachment_metadata():
    from email.message import EmailMessage
    m=EmailMessage();m.set_content('hello');a=Attachment('a.txt',b'abc','text/plain')
    assert attachment_metadata(a)['bytes']==3

def test_attachment_inventory():
    from email.message import EmailMessage
    m=EmailMessage();m.set_content('hello');a=Attachment('a.txt',b'abc','text/plain')
    assert attachment_inventory(attach_files(m,[a]))==(a,)

def test_attachment_names():
    from email.message import EmailMessage
    m=EmailMessage();m.set_content('hello');a=Attachment('a.txt',b'abc','text/plain')
    assert attachment_names(attach_files(m,[a]))==('a.txt',)

def test_attachment_report():
    from email.message import EmailMessage
    m=EmailMessage();m.set_content('hello');a=Attachment('a.txt',b'abc','text/plain')
    assert attachment_report(attach_files(m,[a]))['bytes']==3

def test_require_unique_attachments():
    from email.message import EmailMessage
    m=EmailMessage();m.set_content('hello');a=Attachment('a.txt',b'abc','text/plain')
    assert require_unique_attachments([a])==(a,)

def test_attach_unique():
    from email.message import EmailMessage
    m=EmailMessage();m.set_content('hello');a=Attachment('a.txt',b'abc','text/plain')
    assert attachment_names(attach_unique(m,[a]))==('a.txt',)

def test_attachment_by_name():
    from email.message import EmailMessage
    m=EmailMessage();m.set_content('hello');a=Attachment('a.txt',b'abc','text/plain')
    assert attachment_by_name(attach_files(m,[a]),'a.txt')==a

def test_verify_attachment():
    from email.message import EmailMessage
    m=EmailMessage();m.set_content('hello');a=Attachment('a.txt',b'abc','text/plain')
    assert verify_attachment(a,attachment_digest(a))
