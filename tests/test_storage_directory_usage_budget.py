from pyweb.filesystem import Storage
from pyweb.storage_directory_usage_budget import directory_usage

def test_usage(tmp_path):
    disk=Storage(tmp_path)
    disk.put("a",b"abc")
    disk.put("b",b"de")
    assert directory_usage(disk)=={"files":2,"bytes":5,"truncated":False}
    assert directory_usage(disk,max_files=1)["truncated"]
