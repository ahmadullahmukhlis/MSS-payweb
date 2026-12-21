from pyweb.mail_address_envelope import MailEnvelope

def test_with_sender():
    e=MailEnvelope('sender@example.com',('a@example.com','b@example.com'))
    assert e.with_sender('new@example.com').sender=='new@example.com'

def test_with_recipients():
    e=MailEnvelope('sender@example.com',('a@example.com','b@example.com'))
    assert e.with_recipients(['c@example.com']).recipients==('c@example.com',)

def test_add_recipients():
    e=MailEnvelope('sender@example.com',('a@example.com','b@example.com'))
    assert e.add_recipients('c@example.com').recipient_count()==3

def test_remove_recipients():
    e=MailEnvelope('sender@example.com',('a@example.com','b@example.com'))
    assert e.remove_recipients('a@example.com').recipients==('b@example.com',)

def test_recipient_count():
    e=MailEnvelope('sender@example.com',('a@example.com','b@example.com'))
    assert e.recipient_count()==2

def test_has_recipient():
    e=MailEnvelope('sender@example.com',('a@example.com','b@example.com'))
    assert e.has_recipient('a@example.com')

def test_recipient_domains():
    e=MailEnvelope('sender@example.com',('a@example.com','b@example.com'))
    assert e.recipient_domains()==('example.com',)

def test_split():
    e=MailEnvelope('sender@example.com',('a@example.com','b@example.com'))
    assert len(e.split(1))==2

def test_as_dict():
    e=MailEnvelope('sender@example.com',('a@example.com','b@example.com'))
    assert e.as_dict()['recipients']==['a@example.com','b@example.com']

def test_from_dict():
    e=MailEnvelope('sender@example.com',('a@example.com','b@example.com'))
    assert MailEnvelope.from_dict(e.as_dict())==e
