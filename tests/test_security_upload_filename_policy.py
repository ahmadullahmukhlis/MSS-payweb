import pytest
from pyweb.security_upload_filename_policy import attachment_name
def test_name():
    assert attachment_name("report.pdf",extensions=[".pdf"])=="report.pdf"
    for name in ("../a.pdf","a.exe","a..pdf","a/b.pdf","a.pdf\n"):
        with pytest.raises(ValueError):attachment_name(name,extensions=[".pdf"])
