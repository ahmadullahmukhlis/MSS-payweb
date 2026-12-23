import pytest
from email.message import EmailMessage
from pyweb import mail_file_transport as m
def message():
    e=EmailMessage();e['From']='a@example.test';e['To']='b@example.test';e['Subject']='Test';e.set_content('hello');return e
@pytest.fixture
def spool(tmp_path):return m.FileTransport(tmp_path)

def test_init(tmp_path):
    with pytest.raises(ValueError):m.FileTransport(tmp_path,capacity=0)

def test_identities(spool):
    assert spool.identities()==()

def test_path(spool):
    with pytest.raises(ValueError):spool.path('../x')

def test_send(spool):
    e=message();e['Bcc']='secret@example.test';i=spool.send(e);assert spool.get(i)['Bcc'] is None and e['Bcc'] is not None

def test_read(spool):
    i=spool.send(message());assert b'Subject: Test' in spool.read(i)

def test_get(spool):
    i=spool.send(message());assert str(spool.get(i)['Subject'])=='Test'

def test_metadata(spool):
    i=spool.send(message());assert len(spool.metadata(i)['sha256'])==64

def test_delete(spool):
    i=spool.send(message());assert spool.delete(i) and not spool.delete(i)

def test_clear(spool):
    spool.send(message())
    with pytest.raises(PermissionError):spool.clear()
    assert spool.clear(confirmed=True)==1

def test_report(spool):
    spool.send(message());assert spool.report()['count']==1
