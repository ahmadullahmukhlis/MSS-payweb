import pytest
from pyweb.mail_composition import Mail
from pyweb.mail_inline_images import InlineImage, inline_inventory, with_inline_images

PNG = b"\x89PNG\r\n\x1a\nexample"


def image(cid="logo@example.org"):
    return InlineImage(cid, "logo.png", PNG, "image/png")


def mail():
    return Mail("sender@example.org", "Welcome", "Plain text").to(
        "recipient@example.org").bcc("hidden@example.org").html(
        '<img src="cid:logo@example.org">').attach("document.txt", b"file")


def test_related_mime_and_envelope_privacy():
    m = mail()
    m.embed_images([image()])
    assert m.plain_body().strip() == "Plain text"
    assert "cid:logo@example.org" in m.html_body()
    assert m.attachment_names() == ("document.txt",)
    assert m.recipients() == ["recipient@example.org", "hidden@example.org"]
    assert b"Bcc:" not in m.as_bytes()
    assert any(p.get_content_type() == "multipart/related" for p in m.message.walk())
    rows = inline_inventory(m.message)
    assert rows[0]["cid"] == "<logo@example.org>" and rows[0]["bytes"] == len(PNG)


def test_repeat_and_rollback():
    m = mail().embed_images([image()])
    before = m.as_bytes()
    with pytest.raises(ValueError):
        m.embed_images([image()])
    assert m.as_bytes() == before
    m.embed_images([image("another@example.org")])
    assert len(inline_inventory(m.message)) == 2


def test_shared_attachment_budget():
    m = Mail("sender@example.org", "Subject", "Plain", max_attachment_bytes=20).html("html")
    m.attach("file.txt", b"1234567890")
    with pytest.raises(ValueError):
        m.embed_images([image()])
    assert not inline_inventory(m.message)


def test_invalid_signature_and_cid():
    with pytest.raises(ValueError):
        InlineImage("bad\nid", "a.png", PNG, "image/png")
    with pytest.raises(ValueError):
        InlineImage("logo@example.org", "a.png", b"not png", "image/png")
    with pytest.raises(ValueError):
        InlineImage("logo@example.org", "../a.png", PNG, "image/png")


def test_no_html_and_message_budget():
    plain = Mail("sender@example.org", "Subject", "Plain")
    with pytest.raises(ValueError):
        with_inline_images(plain.message, [image()])
    with pytest.raises(ValueError):
        with_inline_images(mail().message, [image()], max_message_bytes=10)
