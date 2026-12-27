import pytest
from pyweb.envoyer_health import release_file_check

def test_duplicate():
    with pytest.raises(ValueError):release_file_check(["a","a"])

def test_snapshot(tmp_path):
    names=["a"];check=release_file_check(names);names.append("b")
    (tmp_path/"a").touch()
    assert check(tmp_path)

def test_symlink_parent(tmp_path):
    (tmp_path/"actual").mkdir()
    (tmp_path/"actual"/"a").touch()
    (tmp_path/"alias").symlink_to(tmp_path/"actual",target_is_directory=True)
    assert not release_file_check(["alias/a"])(tmp_path)
