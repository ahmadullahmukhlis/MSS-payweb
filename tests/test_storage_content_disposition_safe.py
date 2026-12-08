import pytest
from pyweb.storage_content_disposition_safe import attachment_disposition
def test_attachment():
    assert attachment_disposition("report.pdf").startswith('attachment; filename="report.pdf"')
    assert "%D8" in attachment_disposition("سلام.pdf")
    for bad in ("../a","a\r\n","a\\b"):
        with pytest.raises(ValueError):attachment_disposition(bad)
