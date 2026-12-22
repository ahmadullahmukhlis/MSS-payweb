import pytest,hashlib
from io import BytesIO
from pyweb.filesystem_stream_copy_budget import *
H=lambda b:hashlib.sha256(b).hexdigest()
C=resume_policy(1,2,H(b"ab"))
def test_policy():assert C["offset"]==1
def test_prefix():assert resume_prefix_digest(BytesIO(b"a"),1)==H(b"a")
def test_verify():
    with pytest.raises(ValueError):resume_verify_prefix(BytesIO(b"a"),1,H(b"b"))
def test_reader():assert copy_to_bytes(resume_source(BytesIO(b"a"),BytesIO(b"b"),1))==b"ab"
def test_publish(tmp_path):
    path=tmp_path/"x";resume_publish(BytesIO(b"a"),BytesIO(b"b"),path,C,prefix_digest=H(b"a"));assert path.read_bytes()==b"ab"
def test_remaining():assert resume_remaining(C)==1
def test_headers():assert resume_request_headers(C)=={"Range":"bytes=1-"}
def test_range():assert resume_content_range(C,"bytes 1-1/2")=="bytes 1-1/2"
def test_report():assert resume_report(C)["total"]==2
def test_auth(tmp_path):
    with pytest.raises(PermissionError):resume_authorized_publish(BytesIO(b"a"),BytesIO(b"b"),tmp_path/"x",C,prefix_digest=H(b"a"),actor=None,authorize=lambda *_:True)
