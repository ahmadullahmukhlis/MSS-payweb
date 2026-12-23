import pytest
from pyweb import testing_json_snapshots as m

def test_snapshot(tmp_path):
    value={"id":1,"secret":"abc"}
    assert m.snapshot_status(tmp_path,"sample",value)=="missing"
    with pytest.raises(PermissionError):m.write_snapshot(tmp_path,"sample",value)
    m.write_snapshot(tmp_path,"sample",value,update=True,redactions=[["secret"]])
    assert m.assert_snapshot(tmp_path,"sample",{"id":1,"secret":"xyz"},redactions=[["secret"]])["secret"]=="[redacted]"
    assert m.snapshot_inventory(tmp_path)==("sample",)
    assert m.snapshot_status(tmp_path,"sample",{"id":2})=="changed"

def test_budget():
    with pytest.raises(ValueError):m.snapshot_bytes({"x":123},maximum=2)
    with pytest.raises(ValueError):m.snapshot_name("../x")
