from pyweb.testing_mail_recording_transport import RecordingMailer
from pyweb.testing_mail_privacy_assertions import mail_recipient_counts, mail_subject_counts, assert_mail_recipients, assert_mail_sender, assert_mail_body_contains, assert_mail_no_duplicates, assert_mail_budget, assert_mail_after, mail_privacy_gate, mail_delivery_summary

def test_mail_recipient_counts():
    m=RecordingMailer();m.send('from@example.test','a@example.test','Hello','welcome')
    assert mail_recipient_counts(m)=={'a@example.test':1}


def test_mail_subject_counts():
    m=RecordingMailer();m.send('from@example.test','a@example.test','Hello','welcome')
    assert mail_subject_counts(m)=={'Hello':1}


def test_assert_mail_recipients():
    m=RecordingMailer();m.send('from@example.test','a@example.test','Hello','welcome')
    assert assert_mail_recipients(m,['a@example.test'])


def test_assert_mail_sender():
    m=RecordingMailer();m.send('from@example.test','a@example.test','Hello','welcome')
    assert assert_mail_sender(m,'from@example.test')


def test_assert_mail_body_contains():
    m=RecordingMailer();m.send('from@example.test','a@example.test','Hello','welcome')
    assert assert_mail_body_contains(m,'a@example.test','welcome')


def test_assert_mail_no_duplicates():
    m=RecordingMailer();m.send('from@example.test','a@example.test','Hello','welcome')
    assert assert_mail_no_duplicates(m)


def test_assert_mail_budget():
    m=RecordingMailer();m.send('from@example.test','a@example.test','Hello','welcome')
    assert assert_mail_budget(m)['count']==1


def test_assert_mail_after():
    m=RecordingMailer();m.send('from@example.test','a@example.test','Hello','welcome')
    assert assert_mail_after(m,0,[('a@example.test','Hello')])


def test_mail_privacy_gate():
    m=RecordingMailer();m.send('from@example.test','a@example.test','Hello','welcome')
    assert mail_privacy_gate(m,['secret'])==1


def test_mail_delivery_summary():
    m=RecordingMailer();m.send('from@example.test','a@example.test','Hello','welcome')
    assert mail_delivery_summary(m)['messages']==1
