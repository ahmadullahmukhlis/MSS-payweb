from pyweb.security_upload_filename_policy import *
import pytest

def test_upload_extensions():
    assert upload_extensions([".PDF"])=={".pdf"}

def test_upload_name():
    assert upload_name("File.PDF",extensions=[".pdf"])=="File.PDF"

def test_upload_extension():
    assert upload_extension("x.PDF",extensions=[".pdf"])==".pdf"

def test_upload_stem():
    assert upload_stem("x.pdf",extensions=[".pdf"])=="x"

def test_upload_names():
    assert upload_names(["a.pdf","b.pdf"],extensions=[".pdf"])==("a.pdf","b.pdf")

def test_upload_name_available():
    assert not upload_name_available("A.pdf",["a.pdf"],extensions=[".pdf"])

def test_upload_generated_name():
    assert upload_generated_name("a.pdf",extensions=[".pdf"]).endswith(".pdf")

def test_upload_name_mapping():
    assert len(upload_name_mapping(["a.pdf"],extensions=[".pdf"]))==1

def test_upload_require_signature():
    assert upload_require_signature("x.pdf",b"%PDF-1.7",extensions=[".pdf"])=="application/pdf"

def test_upload_filename_report():
    assert upload_filename_report(["a.pdf"],extensions=[".pdf"])["extensions"]=={".pdf":1}
