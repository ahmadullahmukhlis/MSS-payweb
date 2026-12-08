from pyweb.filesystem import Storage
from pyweb.storage_directory_manifest_pagination import inventory_page
def test_page(tmp_path):
    disk=Storage(tmp_path)
    for name in ("a","b","c"):disk.put(name,b"x")
    first=inventory_page(disk,limit=2)
    assert [x["name"] for x in first["entries"]]==["a","b"]
    second=inventory_page(disk,after=first["next_cursor"],limit=2)
    assert [x["name"] for x in second["entries"]]==["c"]
    assert second["next_cursor"] is None
