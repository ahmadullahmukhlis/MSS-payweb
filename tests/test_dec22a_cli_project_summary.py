import json,pytest
from pyweb.cli_project_summary import *
def starter(p):
    (p/"frontend").mkdir();(p/"frontend/package.json").write_text("{}");(p/"frontend/angular.json").write_text("{}");(p/"pyproject.toml").write_text("")
def test_kind(tmp_path):starter(tmp_path);assert project_starter_kind(tmp_path)=="angular"
def test_files(tmp_path):assert not project_required_files(tmp_path)["pyproject.toml"]
def test_missing(tmp_path):assert project_missing_files(tmp_path)==("pyproject.toml",)
def test_lock(tmp_path):starter(tmp_path);(tmp_path/"frontend/package-lock.json").touch();assert project_frontend_lockfile(tmp_path)==("package-lock.json",)
def test_install(tmp_path):starter(tmp_path);(tmp_path/"frontend/package-lock.json").touch();assert project_install_command(tmp_path)==("npm","ci")
def test_plan(tmp_path):starter(tmp_path);assert project_setup_plan(tmp_path)[-1]["argv"]==("pyweb","dev","--with-frontend")
def test_report(tmp_path):starter(tmp_path);assert project_setup_report(tmp_path)["ready"]
def test_require(tmp_path):
    with pytest.raises(RuntimeError):project_setup_require(tmp_path)
def test_commands(tmp_path):assert "pyweb migrate" in project_setup_commands(tmp_path)[0]
def test_json(tmp_path):assert json.loads(project_setup_json(tmp_path))["starter"]=="backend"
