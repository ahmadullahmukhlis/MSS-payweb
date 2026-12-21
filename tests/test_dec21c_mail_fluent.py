from datetime import datetime,timezone
from pyweb.mail_composition import Mail

def sample():
    return Mail('sender@example.org','Title','Hello').to('a@example.org').cc('b@example.org').bcc('c@example.org')
def test_to_addresses():
    assert sample().to_addresses()==('a@example.org',)
def test_cc_addresses():
    assert sample().cc_addresses()==('b@example.org',)
def test_bcc_addresses():
    assert sample().bcc_addresses()==('c@example.org',)
def test_add_to():
    assert sample().add_to('a@example.org','d@example.org').to_addresses()==('a@example.org','d@example.org')
def test_add_cc():
    assert sample().add_cc('d@example.org').cc_addresses()==('b@example.org','d@example.org')
def test_add_bcc():
    mail=sample().add_bcc('d@example.org')
    assert mail.bcc_addresses()==('c@example.org','d@example.org')
    assert b'Bcc:' not in mail.as_bytes()
def test_with_subject():
    assert str(sample().with_subject('New').message['Subject'])=='New'
def test_with_date():
    assert sample().with_date(datetime(2026,1,1,tzinfo=timezone.utc)).message['Date'].datetime.year==2026
def test_references():
    assert str(sample().references('<a@example.org>','<b@example.org>').message['References'])=='<a@example.org> <b@example.org>'
def test_attachment_inventory():
    assert sample().attach('a.txt',b'hi').attachment_inventory()==({'filename':'a.txt','content_type':'text/plain','bytes':2},)
