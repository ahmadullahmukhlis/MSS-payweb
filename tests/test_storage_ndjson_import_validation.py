import pytest
from pyweb.filesystem import Storage
from pyweb.storage_ndjson_import_validation import read_records
def test_import(tmp_path):
    disk=Storage(tmp_path)
    disk.put("records",b'{"id":1}\n{"id":2}\n')
    assert list(read_records(disk,"records"))==[{"id":1},{"id":2}]
    with pytest.raises(ValueError):list(read_records(disk,"records",max_rows=1))
    with pytest.raises(ValueError):list(read_records(disk,"records",max_line=2))
