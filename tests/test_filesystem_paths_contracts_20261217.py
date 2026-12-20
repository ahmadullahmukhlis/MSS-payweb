import pytest
from pyweb import filesystem_paths as p

@pytest.mark.parametrize("value", [".", "./", "a/\nfile", "a/\tfile", "a/\x7ffile", "a/\x00file"])
def test_reject_unsafe_relative_path(value):
    with pytest.raises(ValueError):
        p.normalize_relative(value)

def test_extension_must_be_string():
    with pytest.raises(ValueError):
        p.replace_extension("a.txt", None)

def test_normalize_valid_path():
    assert p.normalize_relative("a//./file.txt") == "a/file.txt"

def test_root_resolution(tmp_path):
    assert p.resolve_under(tmp_path,"a/file.txt") == tmp_path/"a"/"file.txt"

def test_symlink_escape(tmp_path):
    root=tmp_path/"root"
    root.mkdir()
    (root/"escape").symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(ValueError):
        p.resolve_under(root,"escape/file")
