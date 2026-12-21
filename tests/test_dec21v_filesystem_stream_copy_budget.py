import pytest,hashlib
from io import BytesIO
from pyweb import filesystem_stream_copy_budget as c
def test_doc(): assert c.copy_result_document(c.CopyResult(2,1))=={"bytes_written":2,"chunks":1}
def test_from(): assert c.copy_result_from_document({"bytes_written":2,"chunks":1})==c.CopyResult(2,1)
def test_bytes():
    out=BytesIO();assert c.copy_bytes(b"x",out).bytes_written==1 and out.getvalue()==b"x"
def test_to_bytes(): assert c.copy_to_bytes(BytesIO(b"x"))==b"x"
def test_file(tmp_path):
    a=tmp_path/"a";b=tmp_path/"b";a.write_bytes(b"xx")
    with pytest.raises(ValueError): c.copy_file_exclusive(a,b,maximum=1)
    assert not b.exists()
def test_progress(): assert c.copy_progress(c.CopyResult(1,1),2)["remaining"]==1
def test_exact():
    with pytest.raises(ValueError): c.copy_exact(BytesIO(b"x"),BytesIO(),2)
def test_digest(): assert c.copy_digest(BytesIO(b"x"),BytesIO())["sha256"]==hashlib.sha256(b"x").hexdigest()
def test_verify():
    with pytest.raises(ValueError): c.copy_verify(BytesIO(b"x"),BytesIO(),"0"*64)
def test_total(): assert c.copy_results_total([c.CopyResult(1,1),c.CopyResult(2,1)])==c.CopyResult(3,2)
