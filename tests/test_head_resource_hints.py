import pytest
from pyweb.head import Head
def test_safe_resource_hints():
    head=Head(preload=[("https://cdn.example.test/font.woff2","font")],preconnect=["https://cdn.example.test"])
    html=str(head.render())
    assert 'rel="preload"' in html and 'as="font" crossorigin="anonymous"' in html
    assert 'rel="preconnect"' in html
    assert "preload" not in str(Head().render())
@pytest.mark.parametrize("head",[Head(preload=[("javascript:alert(1)","script")]),Head(preload=[("https://example.test/a","bad")]),Head(preconnect=["https://example.test/path"]),Head(preconnect=["https://example.test","https://example.test"])])
def test_invalid_hints_rejected(head):
    with pytest.raises(ValueError):head.render()
