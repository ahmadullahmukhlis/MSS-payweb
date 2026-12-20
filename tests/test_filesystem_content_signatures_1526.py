import pytest
from pyweb.filesystem_content_signatures import detect_content,matches_content
def test_signatures():
    assert detect_content(b"%PDF-1.7")=="application/pdf"
    assert detect_content(b"GIF89a")=="image/gif"
    assert detect_content(b"unknown") is None
    assert matches_content(b"\xff\xd8\xff",{"image/jpeg"})
    assert not matches_content(b"unknown",{None})
    with pytest.raises(TypeError): detect_content("PDF")
