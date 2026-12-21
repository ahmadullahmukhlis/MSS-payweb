import pytest
from pyweb import filesystem_paths as p
def test_parts(): assert p.path_parts("a/b.txt")==("a","b.txt")
def test_relative():
    assert p.path_relative_to("a/b/c","a")=="b/c"
    with pytest.raises(ValueError): p.path_relative_to("ab/c","a")
def test_common(): assert p.path_common_parent(["a/b/x","a/c/y"])=="a"
def test_ancestors(): assert p.path_ancestors("a/b/c")==("a/b","a")
def test_name(): assert p.path_with_name("a/b","c")=="a/c"
def test_inventory():
    assert p.path_inventory(["a//b"])==("a/b",)
    with pytest.raises(ValueError): p.path_inventory(["a/b","a//b"])
def test_suffix(): assert p.path_by_suffix(["a.TXT","b.txt"])=={".txt":("a.TXT","b.txt")}
def test_select(): assert p.path_select_directory(["a/b","ab/c"],"a")==("a/b",)
def test_missing(tmp_path): assert p.path_missing_files(tmp_path,["a"])==("a",)
def test_require(tmp_path):
    (tmp_path/"a").write_text("x")
    assert p.path_require_files(tmp_path,["a"])==(tmp_path/"a",)
    with pytest.raises(ValueError): p.path_require_files(tmp_path,["b"])
