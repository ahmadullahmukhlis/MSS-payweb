import pytest
from io import BytesIO
from pyweb import filesystem_content_signatures as s
P=b"%PDF-1.7";A=["application/pdf"]
def test_types(): assert "application/pdf" in s.signature_types()
def test_policy():
    with pytest.raises(ValueError): s.signature_policy(["text/plain"])
def test_require(): assert s.signature_require(P,A)=="application/pdf"
def test_read():
    f=BytesIO(P);assert s.signature_read(f)==P and f.tell()==0
def test_stream(): assert s.signature_stream(BytesIO(P))=="application/pdf"
def test_file(tmp_path):
    p=tmp_path/"a";p.write_bytes(P);assert s.signature_file(p)=="application/pdf"
def test_extension(): assert s.signature_extension("a.PDF")==".pdf"
def test_expected(): assert s.signature_expected_type("a.pdf")=="application/pdf"
def test_upload():
    with pytest.raises(ValueError): s.signature_upload("a.png",P,A)
def test_batch(): assert s.signature_batch([("a.pdf",P)],A)=={"a.pdf":"application/pdf"}
