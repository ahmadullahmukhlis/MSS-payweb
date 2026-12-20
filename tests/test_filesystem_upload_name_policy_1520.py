import pytest
from pyweb.filesystem_upload_name_policy import upload_name
def test_name():
    assert upload_name("a.PDF",extensions=[".pdf"])=="a.PDF"
    assert upload_name("e\u0301.txt")=="é.txt"
    with pytest.raises(ValueError): upload_name("../a.txt")
    with pytest.raises(ValueError): upload_name("a.exe",extensions=[".pdf"])
    with pytest.raises(ValueError): upload_name("a\x00.txt")
