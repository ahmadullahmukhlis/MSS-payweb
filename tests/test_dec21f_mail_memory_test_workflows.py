from pyweb.mail_memory_transport import MemoryTransport

def test_matching_recipient():
    from email.message import EmailMessage
    m=EmailMessage();m['From']='sender@example.com';m['To']='a@example.com';m['Subject']='hello';m.set_content('body')
    t=MemoryTransport();t.send(m)
    assert len(t.matching_recipient('a@example.com'))==1

def test_matching_sender():
    from email.message import EmailMessage
    m=EmailMessage();m['From']='sender@example.com';m['To']='a@example.com';m['Subject']='hello';m.set_content('body')
    t=MemoryTransport();t.send(m)
    assert len(t.matching_sender('sender@example.com'))==1

def test_assert_subject_sequence():
    from email.message import EmailMessage
    m=EmailMessage();m['From']='sender@example.com';m['To']='a@example.com';m['Subject']='hello';m.set_content('body')
    t=MemoryTransport();t.send(m)
    assert t.assert_subject_sequence('hello') is None

def test_assert_body_contains():
    from email.message import EmailMessage
    m=EmailMessage();m['From']='sender@example.com';m['To']='a@example.com';m['Subject']='hello';m.set_content('body')
    t=MemoryTransport();t.send(m)
    assert t.assert_body_contains('hello','body') is None

def test_assert_attachment():
    from email.message import EmailMessage
    m=EmailMessage();m['From']='sender@example.com';m['To']='a@example.com';m['Subject']='hello';m.set_content('body')
    t=MemoryTransport();t.send(m)
    assert (m.add_attachment(b'a',maintype='application',subtype='octet-stream',filename='a.bin') is None) and (t.send(m) is None) and t.assert_attachment('hello','a.bin') is None

def test_total_bytes():
    from email.message import EmailMessage
    m=EmailMessage();m['From']='sender@example.com';m['To']='a@example.com';m['Subject']='hello';m.set_content('body')
    t=MemoryTransport();t.send(m)
    assert t.total_bytes()>0

def test_checkpoint():
    from email.message import EmailMessage
    m=EmailMessage();m['From']='sender@example.com';m['To']='a@example.com';m['Subject']='hello';m.set_content('body')
    t=MemoryTransport();t.send(m)
    assert t.checkpoint()==1

def test_since():
    from email.message import EmailMessage
    m=EmailMessage();m['From']='sender@example.com';m['To']='a@example.com';m['Subject']='hello';m.set_content('body')
    t=MemoryTransport();t.send(m)
    assert len(t.since(0))==1

def test_assert_empty():
    from email.message import EmailMessage
    m=EmailMessage();m['From']='sender@example.com';m['To']='a@example.com';m['Subject']='hello';m.set_content('body')
    t=MemoryTransport();t.send(m)
    assert t.drain() and t.assert_empty() is None

def test_report():
    from email.message import EmailMessage
    m=EmailMessage();m['From']='sender@example.com';m['To']='a@example.com';m['Subject']='hello';m.set_content('body')
    t=MemoryTransport();t.send(m)
    assert t.report()['count']==1
