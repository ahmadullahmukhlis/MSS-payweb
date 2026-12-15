from pyweb.filesystem import Storage

def test_directory_listing_excludes_symlinks(tmp_path):
    disk=Storage(tmp_path/"disk")
    disk.put("a/b/item",b"x")
    disk.path("empty").mkdir()
    outside=tmp_path/"outside";outside.mkdir()
    (disk.root/"link").symlink_to(outside,target_is_directory=True)
    assert disk.directories()==["a","empty"]
    assert disk.directories(recursive=True)==["a","a/b","empty"]
    assert disk.directories("a")==["a/b"]
