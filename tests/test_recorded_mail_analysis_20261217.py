import pytest
from pyweb import testing_mail_recording_transport as m
def recorder():
    r=m.RecordingMailer()
    r.send("a@example.com","b@example.com","Hello","World")
    return r

def test_matching():
    assert len(recorder().matching(subject="Hello"))==1

def test_count():
    assert recorder().count(recipient="unknown")==0

def test_recipients():
    assert recorder().recipients()==("b@example.com",)

def test_subjects():
    assert recorder().subjects()==("Hello",)

def test_last():
    assert recorder().last().body=="World"

def test_assert_nothing_sent():
    with pytest.raises(AssertionError):
        recorder().assert_nothing_sent()

def test_assert_not_sent():
    recorder().assert_not_sent("unknown")

def test_assert_body():
    recorder().assert_body("b@example.com","World")

def test_assert_sequence():
    recorder().assert_sequence(("b@example.com","Hello"))

def test_drain():
    r=recorder();assert len(r.drain())==1 and r.count()==0
