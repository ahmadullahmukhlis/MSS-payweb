import pytest
from pyweb import storage_quarantine_ingest as m
from io import BytesIO
class Disk:
    def __init__(self):self.data={}
    def put(self,n,v):self.data[n]=v
def allow(*a):return True

def test_validate_ingest_limits():
    with pytest.raises(ValueError):m.validate_ingest_limits(True,1)

def test_stage_upload(tmp_path):
    assert m.stage_upload(BytesIO(b"abc"),tmp_path/"a")["bytes"]==3

def test_scan_staged():
    with pytest.raises(PermissionError):m.scan_staged("x",lambda p:False)

def test_read_staged(tmp_path):
    p=tmp_path/"a";r=m.stage_upload(BytesIO(b"x"),p);p.write_bytes(b"y")
    with pytest.raises(ValueError):m.read_staged(p,r)

def test_staged_upload():
    with m.staged_upload(BytesIO(b"x")) as (p,r):assert p.exists() and r["bytes"]==1
    assert not p.exists()

def test_scan_snapshot():
    assert m.scan_snapshot(BytesIO(b"x"),lambda p:True)[0]==b"x"

def test_ingest_checked():
    d=Disk();m.ingest_checked(BytesIO(b"x"),d,"a",lambda p:True);assert d.data["a"]==b"x"

def test_ingest_authorized():
    with pytest.raises(PermissionError):m.ingest_authorized(BytesIO(b"x"),Disk(),"a",allow,actor=None,authorize=allow)

def test_scan_report():
    assert m.scan_report(BytesIO(b"x"),allow)["accepted"]

def test_ingest_expected():
    d=Disk()
    with pytest.raises(ValueError):m.ingest_expected(BytesIO(b"x"),d,"a",allow,"0"*64)
    assert not d.data
