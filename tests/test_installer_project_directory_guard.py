import pytest
from pyweb.installer_project_directory_guard import prepare_project_directory
def test_target(tmp_path):
    target=prepare_project_directory(tmp_path,"demo-app")
    assert target.is_dir()
    with pytest.raises(FileExistsError):prepare_project_directory(tmp_path,"demo-app")
    with pytest.raises(ValueError):prepare_project_directory(tmp_path,"../outside")
    (tmp_path/"link").symlink_to(target,target_is_directory=True)
    with pytest.raises(FileExistsError):prepare_project_directory(tmp_path,"link")
