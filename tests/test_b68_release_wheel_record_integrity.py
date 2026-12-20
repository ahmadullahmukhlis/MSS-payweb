import base64,csv,hashlib,io,zipfile
import pytest
from pyweb.release_wheel_record_integrity import verify_record
RECORD="demo.dist-info/RECORD"
def wheel(tmp_path,*,name="demo.py",data=b"abc",rows=None,directory=False):
    p=tmp_path/"demo.whl"
    h="sha256="+base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")
    if rows is None: rows=[[name,h,str(len(data))],[RECORD,"",""]]
    out=io.StringIO()
    csv.writer(out).writerows(rows)
    with zipfile.ZipFile(p,"w") as z:
        z.writestr(name,data)
        if directory:z.writestr("folder/","")
        z.writestr(RECORD,out.getvalue())
    return p
def test_stream(tmp_path): assert verify_record(wheel(tmp_path,data=b"x"*140000))==2
def test_directory(tmp_path): assert verify_record(wheel(tmp_path,directory=True))==2
def test_record_budget(tmp_path):
    with pytest.raises(ValueError): verify_record(wheel(tmp_path),max_record_bytes=1)
def test_bad_policy(tmp_path):
    with pytest.raises(ValueError): verify_record(wheel(tmp_path),max_members=True)
def test_member_budget(tmp_path):
    with pytest.raises(ValueError): verify_record(wheel(tmp_path),max_members=1)
def test_total_budget(tmp_path):
    with pytest.raises(ValueError): verify_record(wheel(tmp_path),max_bytes=1)
def test_alias(tmp_path):
    with pytest.raises(ValueError): verify_record(wheel(tmp_path,name="./demo.py"))
def test_directory_record(tmp_path):
    with pytest.raises(ValueError): verify_record(wheel(tmp_path,directory=True,rows=[["folder/","",""],[RECORD,"",""]]))
def test_bad_row(tmp_path):
    with pytest.raises(ValueError): verify_record(wheel(tmp_path,rows=[["demo.py"]]))
def test_mismatch(tmp_path):
    with pytest.raises(ValueError): verify_record(wheel(tmp_path,rows=[["demo.py","sha256=bad","3"],[RECORD,"",""]]))
