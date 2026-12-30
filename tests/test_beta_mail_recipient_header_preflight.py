import pytest
from pyweb.services import Mailer


@pytest.mark.parametrize("helper,header", [("with_cc","Cc"),("with_bcc","Bcc")])
def test_recipient_header_preflight_preserves_original_header(helper,header):
    mailer=Mailer("localhost")
    message=mailer.compose_text("sender@example.org","to@example.org","Subject","Body")
    update=getattr(mailer,helper)
    update(message,["first@example.org"])
    for address in (" ", "other@example.org\r\nBcc: hidden@example.org", "bad\x00@example.org", "bad\x7f@example.org"):
        with pytest.raises(ValueError):
            update(message,[address])
        assert str(message[header])=="first@example.org"
    assert update(message,["second@example.org","third@example.org"]) is message
    assert str(message[header])=="second@example.org, third@example.org"
