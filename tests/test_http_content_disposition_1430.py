import pytest
from pyweb.http_content_disposition import attachment_header
def test_attachment():
    assert 'filename="a.pdf"' in attachment_header("a.pdf")
    assert '%C3%A9' in attachment_header("é.pdf")
    assert '%20' in attachment_header("a b")
    with pytest.raises(ValueError): attachment_header("../a")
    with pytest.raises(ValueError): attachment_header("a\r\n")
