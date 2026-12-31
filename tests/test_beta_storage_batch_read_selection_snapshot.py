import pytest
from pyweb.filesystem import Storage


@pytest.mark.parametrize("helper,callback",[
    ("metadata_many","metadata"),("checksum_many","checksum"),("get_many","get_bounded")
])
def test_batch_inventory_remains_stable_during_file_reads(tmp_path,monkeypatch,helper,callback):
    disk=Storage(tmp_path)
    names=["first","second"]
    seen=[]
    def read(name,**kwargs):
        names[:]=["unselected"]
        seen.append(name)
        return b"x"
    monkeypatch.setattr(disk,callback,read)
    options={"max_bytes":2} if helper=="get_many" else {}
    assert getattr(disk,helper)(names,**options)=={"first":b"x","second":b"x"}
    assert seen==["first","second"]
