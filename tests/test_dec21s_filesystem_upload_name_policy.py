import pytest
from pyweb import filesystem_upload_name_policy as u
def test_extension(): assert u.upload_extension("a.PDF")==".pdf"
def test_stem(): assert u.upload_stem("a.pdf")=="a"
def test_inventory():
    assert u.upload_inventory(["a.pdf"],extensions=[".pdf"])==("a.pdf",)
    with pytest.raises(ValueError): u.upload_inventory(["a.pdf","A.pdf"])
def test_bytes(): assert u.upload_name_bytes("é.txt")==6
def test_rename(): assert u.upload_rename("a.pdf","b")=="b.pdf"
def test_generated(): assert u.upload_generated_name("a.pdf").endswith(".pdf")
def test_groups(): assert u.upload_name_groups(["a.pdf","b.txt"])=={".pdf":("a.pdf",),".txt":("b.txt",)}
def test_plan(): assert u.upload_path_plan("uploads",["a.pdf"])=={"a.pdf":"uploads/a.pdf"}
def test_generated_plan(): assert u.upload_generated_plan("uploads",["a.pdf"])["a.pdf"].startswith("uploads/")
def test_available(tmp_path):
    (tmp_path/"uploads").mkdir();(tmp_path/"uploads"/"a.pdf").write_bytes(b"")
    with pytest.raises(FileExistsError): u.upload_require_available(tmp_path,"uploads",["a.pdf"])
