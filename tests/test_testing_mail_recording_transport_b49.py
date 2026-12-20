import pytest
from pyweb.testing_mail_recording_transport import RecordingMailer,RecordedMail
A=RecordedMail('a@example.test','b@example.test','Hello','Body')
def setup(**kw):
    m=RecordingMailer(**kw);m.send(A.sender,A.recipient,A.subject,A.body);return m

def test_snapshot():
    assert setup().snapshot()==(A,)

def test_sender():
    assert setup().assert_sent(A.recipient,sender=A.sender)==(A,)

def test_body():
    assert setup().assert_sent(A.recipient,body='Body')==(A,)

def test_subject():
    assert setup().assert_sent(A.recipient,subject='Hello')==(A,)

def test_wrong_sender():
    with pytest.raises(AssertionError):setup().assert_sent(A.recipient,sender='wrong')

def test_zero_count():
    assert setup().assert_sent('missing',count=0)==()

def test_sequence():
    setup().assert_sequence([A])

def test_wrong_sequence():
    with pytest.raises(AssertionError):setup().assert_sequence([])

def test_invalid_count():
    with pytest.raises(ValueError):setup().assert_sent(A.recipient,count=True)

def test_reset():
    m=setup(limit=1);m.reset();m.send(A.sender,A.recipient,A.subject,A.body);assert m.snapshot()==(A,)
