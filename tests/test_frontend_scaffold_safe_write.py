import pytest
from pyweb.scaffold import write, frontend, new_project

@pytest.mark.parametrize("name", ["../escape", "/absolute"])
def test_invalid_output(tmp_path, name):
    with pytest.raises(ValueError):
        write(tmp_path, name, "content")

def test_symlink_escape(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (root / "link").symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError):
        write(root, "link/file", "content")
    assert not (outside / "file").exists()

def test_invalid_project_type():
    with pytest.raises(ValueError):
        new_project(None)

def test_dangling_frontend_target(tmp_path):
    (tmp_path / "frontend").symlink_to(tmp_path / "missing")
    with pytest.raises(ValueError):
        frontend(tmp_path, "angular")
