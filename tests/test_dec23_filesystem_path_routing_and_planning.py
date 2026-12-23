import pytest
from pyweb import filesystem_paths as p

def test_storage_path_planning(tmp_path):
    paths=["src/a.py","src/b.txt","docs/.hidden"]
    assert p.path_rebase("src/a.py","src","lib")=="lib/a.py"
    assert p.path_replace_prefix(paths,"src","lib")==("lib/a.py","lib/b.txt","docs/.hidden")
    assert p.path_by_directory(paths)=={"src":("src/a.py","src/b.txt"),"docs":("docs/.hidden",)}
    assert p.path_select_extensions(paths,[".py"])==("src/a.py",)
    assert p.path_visible(paths)==("src/a.py","src/b.txt")
    assert p.path_conflicts(["a","A"],case_insensitive=True)=={"a":("a","A")}
    assert p.path_file_directory_conflicts(["a","a/b"])==(("a","a/b"),)
    assert p.path_move_plan(paths,"src","lib")=={"src/a.py":"lib/a.py","src/b.txt":"lib/b.txt"}
    (tmp_path/"src").mkdir()
    assert p.path_existing_directories(tmp_path,["src","docs"])==("src",)
    assert p.path_destination(tmp_path,"src/a.py")==tmp_path/"src/a.py"
    (tmp_path/"src/a.py").write_text("x")
    with pytest.raises(ValueError): p.path_destination(tmp_path,"src/a.py")
    with pytest.raises(ValueError): p.path_move_plan(["src/a","lib/a"],"src","lib")
    with pytest.raises(ValueError): p.path_destination(tmp_path,"../outside")
