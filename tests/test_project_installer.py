import pytest
from pyweb.project_installer import install

def test_explicit_parent_and_no_overwrite(tmp_path):
    root=install(tmp_path,"demo",kind="api")
    assert (root/"main.py").is_file()
    assert (root/".env").stat().st_mode&0o777==0o600
    assert "APP_KEY=\n" not in (root/".env").read_text()
    with pytest.raises(FileExistsError):install(tmp_path,"demo")
    assert (root/"main.py").is_file()

def test_failed_install_cleans_only_new_project(tmp_path,monkeypatch):
    (tmp_path/"keep").mkdir()
    def failed(*args):raise RuntimeError("frontend failed")
    monkeypatch.setattr("pyweb.project_installer.frontend",failed)
    with pytest.raises(RuntimeError):install(tmp_path,"failed",kind="angular")
    assert not (tmp_path/"failed").exists()
    assert (tmp_path/"keep").is_dir()
