from pyweb.mail_memory_transport import MemoryTransport

def test_subjects():
    from email.message import EmailMessage
    m=MemoryTransport()
    e=EmailMessage();e['To']='a@example.test';e['Subject']='Hello';e.set_content('Body')
    m.send(e)
    assert m.subjects()==('Hello',)

def test_matching_subject():
    from email.message import EmailMessage
    m=MemoryTransport()
    e=EmailMessage();e['To']='a@example.test';e['Subject']='Hello';e.set_content('Body')
    m.send(e)
    assert len(m.matching_subject('Hello'))==1

def test_to_addresses():
    from email.message import EmailMessage
    m=MemoryTransport()
    e=EmailMessage();e['To']='a@example.test';e['Subject']='Hello';e.set_content('Body')
    m.send(e)
    assert m.to_addresses()==('a@example.test',)

def test_assert_sent_to():
    from email.message import EmailMessage
    m=MemoryTransport()
    e=EmailMessage();e['To']='a@example.test';e['Subject']='Hello';e.set_content('Body')
    m.send(e)
    assert m.assert_sent_to('a@example.test') is None

def test_assert_not_sent_to():
    from email.message import EmailMessage
    m=MemoryTransport()
    e=EmailMessage();e['To']='a@example.test';e['Subject']='Hello';e.set_content('Body')
    m.send(e)
    assert m.assert_not_sent_to('b@example.test') is None

def test_assert_count():
    from email.message import EmailMessage
    m=MemoryTransport()
    e=EmailMessage();e['To']='a@example.test';e['Subject']='Hello';e.set_content('Body')
    m.send(e)
    assert m.assert_count(1) is None

def test_assert_subject():
    from email.message import EmailMessage
    m=MemoryTransport()
    e=EmailMessage();e['To']='a@example.test';e['Subject']='Hello';e.set_content('Body')
    m.send(e)
    assert m.assert_subject('Hello') is None

def test_first():
    from email.message import EmailMessage
    m=MemoryTransport()
    e=EmailMessage();e['To']='a@example.test';e['Subject']='Hello';e.set_content('Body')
    m.send(e)
    assert str(m.first()['Subject'])=='Hello'

def test_last():
    from email.message import EmailMessage
    m=MemoryTransport()
    e=EmailMessage();e['To']='a@example.test';e['Subject']='Hello';e.set_content('Body')
    m.send(e)
    assert str(m.last()['Subject'])=='Hello'

def test_remaining_capacity():
    from email.message import EmailMessage
    m=MemoryTransport()
    e=EmailMessage();e['To']='a@example.test';e['Subject']='Hello';e.set_content('Body')
    m.send(e)
    assert m.remaining_capacity()==99
