import pytest
from itertools import repeat
from pyweb.filesystem_upload_name_policy import upload_name

def test_extension_policy():
    assert upload_name("Report.PDF",extensions=[".pdf"])=="Report.PDF"
    with pytest.raises(ValueError):upload_name("report.pdf",extensions=repeat(".pdf"))
    with pytest.raises(ValueError):upload_name("report.pdf",extensions=["pdf"])
