import base64,hashlib,zipfile,pytest
from pyweb.release_wheel_record_integrity import verify_record
def test_record(tmp_path):
    path=tmp_path/"demo.whl"
    data=b"hello"
    digest=base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")
    def build(content):
        with zipfile.ZipFile(path,"w") as z:
            z.writestr("demo.py",content)
            z.writestr("demo.dist-info/RECORD",f"demo.py,sha256={digest},5\ndemo.dist-info/RECORD,,\n")
    build(data)
    assert verify_record(path)==2
    build(b"wrong")
    with pytest.raises(ValueError):verify_record(path)
