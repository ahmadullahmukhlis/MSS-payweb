from email import policy
from email.parser import BytesParser
from pyweb.services import Mailer


def test_serialized_message_removes_all_blind_copy_headers():
    mailer=Mailer("localhost")
    message=mailer.compose_text("sender@example.org","to@example.org","Subject","Body")
    message["Bcc"]="hidden@example.org"
    message["Resent-Bcc"]="resent-hidden@example.org"
    message["Resent-Bcc"]="second-hidden@example.org"
    message["Resent-To"]="visible@example.org"
    raw=mailer.serialize_message(message)
    decoded=BytesParser(policy=policy.default).parsebytes(raw)
    assert decoded.get_all("Bcc")==None
    assert decoded.get_all("Resent-Bcc")==None
    assert str(decoded["Resent-To"])=="visible@example.org"
    assert len(message.get_all("Resent-Bcc"))==2
    assert str(message["Bcc"])=="hidden@example.org"
    assert b"resent-hidden@example.org" not in raw
