import pytest
from pyweb import mail_composition as m

def test_task_1():
    """Clear envelope recipients."""
    mail=m.Mail("a@example.com","Subject").to("b@example.com").bcc("c@example.com")
    assert mail.clear_recipients().recipients()==[]

def test_task_2():
    """Inspect sender and envelope recipients."""
    mail=m.Mail("a@example.com","Subject").bcc("c@example.com")
    assert mail.envelope()=={"sender":"a@example.com","recipients":["c@example.com"]}
    assert "Bcc" not in mail.message

def test_task_3():
    """Inspect attachment filenames."""
    assert m.Mail("a@example.com","S").attach("x.txt",b"hi").attachment_names()==("x.txt",)

def test_task_4():
    """Measure decoded attachment bytes."""
    assert m.Mail("a@example.com","S").attach("x.txt",b"hi").attachment_size()==2

def test_task_5():
    """Enforce total attachment budget."""
    with pytest.raises(ValueError):
        m.Mail("a@example.com","S").attach("x.txt",b"hi").enforce_attachment_budget(1)

def test_task_6():
    """Inspect plain text alternative."""
    assert m.Mail("a@example.com","S","hello").plain_body().strip()=="hello"

def test_task_7():
    """Inspect HTML alternative."""
    assert m.Mail("a@example.com","S").html("<b>x</b>").html_body().strip()=="<b>x</b>"

def test_task_8():
    """Set HTTPS list-unsubscribe header."""
    mail=m.Mail("a@example.com","S").unsubscribe("https://example.com/unsubscribe")
    assert str(mail.message["List-Unsubscribe"])=="<https://example.com/unsubscribe>"

def test_task_9():
    """Set one-click unsubscribe metadata."""
    mail=m.Mail("a@example.com","S").one_click_unsubscribe("https://example.com/u")
    assert str(mail.message["List-Unsubscribe-Post"])=="List-Unsubscribe=One-Click"

def test_task_10():
    """Validate reply threading identifier."""
    mail=m.Mail("a@example.com","S").in_reply_to("<id@example.com>")
    assert str(mail.message["In-Reply-To"])=="<id@example.com>"
