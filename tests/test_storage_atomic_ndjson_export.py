import pytest,json
from pyweb.filesystem import Storage
from pyweb.storage_atomic_ndjson_export import export_records
def test_export(tmp_path):
    disk=Storage(tmp_path)
    disk.put("report",b"previous")
    with pytest.raises(ValueError):export_records(disk,"report",[{"id":1},{"id":2}],max_rows=1)
    assert disk.get("report")==b"previous"
    export_records(disk,"report",[{"id":1},{"id":2}])
    assert [json.loads(line) for line in disk.get("report").splitlines()]==[{"id":1},{"id":2}]
