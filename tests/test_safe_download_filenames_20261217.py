import pytest
from pyweb import storage_content_disposition_safe as m

def test_validate_filename():
    with pytest.raises(ValueError):
        m.validate_filename("../x")

def test_ascii_filename():
    assert m.ascii_filename("é.txt")=="_.txt"

def test_encoded_filename():
    assert m.encoded_filename("é.txt")=="%C3%A9.txt"

def test_inline_disposition():
    assert m.inline_disposition("x.txt").startswith("inline;")

def test_content_disposition():
    assert m.content_disposition("x.txt")==m.attachment_disposition("x.txt")

def test_normalized_filename():
    assert m.normalized_filename("e\u0301.txt")=="é.txt"

def test_filename_extension():
    assert m.filename_extension("FILE.PDF")==".pdf"

def test_require_extension():
    with pytest.raises(ValueError):
        m.require_extension("x.exe",[".pdf"])

def test_download_headers():
    assert m.download_headers("x",size=0)["Content-Length"]=="0"

def test_filename_byte_budget():
    with pytest.raises(ValueError):
        m.filename_byte_budget("é",1)
