from pyweb.testing_mail_recording_transport import *
import pytest
def mailer():
    m=RecordingMailer();m.send("a@example.com","b@example.com","hello","body");return m
def capture_test():
    m=RecordingMailer()
    with mail_capture_scope(m) as captured: m.send("a","b","c","d")
    return len(captured)==1

def test_original_record_sequence():
    m=mailer();m.assert_sequence(m.snapshot())
def test_recipient_pair_sequence():
    m=mailer();m.assert_sequence(("b@example.com","hello"))

def test_assert_message_sequence():
    assert assert_message_sequence(mailer(),mailer().snapshot())[0].subject=="hello"

def test_assert_recipient_sequence():
    assert assert_recipient_sequence(mailer(),[("b@example.com","hello")])

def test_mail_checkpoint():
    assert mail_checkpoint(mailer())==1

def test_mail_since():
    assert mail_since(mailer(),1)==()

def test_mail_assert_count_since():
    assert len(mail_assert_count_since(mailer(),0,1))==1

def test_mail_assert_unique():
    assert mail_assert_unique(mailer())

def test_mail_assert_body_contains():
    assert len(mail_assert_body_contains(mailer(),"b@example.com","body"))==1

def test_mail_assert_no_body_text():
    assert mail_assert_no_body_text(mailer(),"secret")

def test_mail_recipient_counts():
    assert mail_recipient_counts(mailer())=={"b@example.com":1}

def test_mail_capture_scope():
    assert capture_test()
