import pytest
from pyweb.testing_mail_recording_transport import RecordingMailer

def test_mail():
    mail=RecordingMailer(limit=1)
    mail.send("a@example.org","b@example.org","Subject","Body")
    assert mail.assert_sent("b@example.org",subject="Subject")[0].body=="Body"
    with pytest.raises(RuntimeError):mail.send("a","b","s","b")
    mail.reset()
    mail.assert_sent("b@example.org",count=0)
