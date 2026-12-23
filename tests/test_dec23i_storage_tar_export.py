import io,tarfile
import pytest
from pyweb.filesystem import Storage
from pyweb.storage_tar_export import *
POLICY={"actor":"u","authorize":lambda *a:True}
ITEMS=[TarObject("a","folder/a"),TarObject("b","b")]
@pytest.fixture
def disk(tmp_path):
    d=Storage(tmp_path);d.put("a",b"abc");d.put("b",b"def");return d
def test_limits():
    assert tar_export_limits(maximum_bytes=10240)[1]==10240
def test_plan():
    assert tar_export_plan(ITEMS)[0].name=="b"
    with pytest.raises(ValueError): tar_export_plan([TarObject("a","../a")])
def test_authorized():
    with pytest.raises(PermissionError): tar_export_authorized(ITEMS,actor="u",authorize=lambda *a:False)
def test_header():
    h=tar_member_header("a",3)
    assert h.mtime==0 and h.mode==0o600
def test_size():
    assert tar_export_size([3,3])==10240
def test_bytes(disk):
    raw=tar_export_bytes(disk,ITEMS,**POLICY)
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        assert t.getnames()==["b","folder/a"]
        assert t.extractfile("folder/a").read()==b"abc"
    assert raw==tar_export_bytes(disk,ITEMS,**POLICY)
def test_digest():
    assert len(tar_export_digest(b"abc"))==64
def test_report(disk):
    assert tar_export_report(disk,ITEMS,**POLICY)["bytes"]==10240
def test_publish(disk):
    tar_export_publish(disk,ITEMS,"result.tar",disk,**POLICY)
    assert disk.exists("result.tar")
    with pytest.raises(FileExistsError):tar_export_publish(disk,ITEMS,"result.tar",disk,**POLICY)
def test_response(disk):
    r=tar_export_response(disk,ITEMS,"result.tar",**POLICY)
    assert r.headers["cache-control"]=="private, no-store"
def test_budget(disk):
    disk.put("a",b"x"*20000)
    with pytest.raises(ValueError):tar_export_bytes(disk,ITEMS,maximum_bytes=10240,**POLICY)
