import pytest
from pyweb.testing_mail_recording_transport import RecordingMailer
from pyweb.testing_mail_privacy_assertions import assert_mail_inventory, assert_mail_excludes
def mailer():
    m=RecordingMailer();m.send('s@example.com','a@example.com','Hi','Body');m.send('s@example.com','b@example.com','Hi','Other')
    return m

def test_exact_inventory():
    assert assert_mail_inventory(mailer(),[('a@example.com','Hi'),('b@example.com','Hi')])==2

def test_partial_inventory():
    assert assert_mail_inventory(mailer(),[('b@example.com','Hi')],exact=False)==1

def test_unexpected_recipient():
    with pytest.raises(AssertionError): assert_mail_inventory(mailer(),[('c@example.com','Hi')],exact=False)

def test_exact_order():
    with pytest.raises(AssertionError): assert_mail_inventory(mailer(),[('b@example.com','Hi'),('a@example.com','Hi')])

def test_duplicate_expectation():
    with pytest.raises(AssertionError): assert_mail_inventory(mailer(),[('a@example.com','Hi')]*2,exact=False)

def test_safe_content():
    assert assert_mail_excludes(mailer(),['secret'])==2

def test_body_exclusion():
    with pytest.raises(AssertionError,match='Forbidden text'): assert_mail_excludes(mailer(),['Body'])

def test_recipient_exclusion():
    with pytest.raises(AssertionError): assert_mail_excludes(mailer(),['b@example.com'])

def test_empty_forbidden_rejected():
    with pytest.raises(ValueError): assert_mail_excludes(mailer(),[''])

def test_budget():
    with pytest.raises(ValueError): assert_mail_excludes(mailer(),['one','two'],maximum=1)
